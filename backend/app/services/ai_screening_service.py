"""AI disease screening (F6).

The owner uploads a photo and answers a few questions. If GEMINI_API_KEY is set,
Google's Gemini model (free tier) analyses the photo and answers; otherwise, or if
the call fails, a built-in rule-based checker is used. Every result carries a
"not a medical diagnosis" disclaimer and is saved to the pet's health record.
"""
import base64
import json
import logging

import httpx
from fastapi import UploadFile
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.exceptions import BadRequestError, ResourceNotFoundError
from app.core.storage import local_path, save_upload
from app.core.timeutils import to_local, utc_now
from app.models.ai_screening_report import AiScreeningReport
from app.models.health_record import HealthRecord, RecordType
from app.models.pet import Pet
from app.models.user import User
from app.repositories import ai_screening_repository, health_record_repository, pet_repository
from app.services import pet_service
from app.views.ai_screening import PossibleCondition, ScreeningQuestion, ScreeningResponse

logger = logging.getLogger("app.ai")
GEMINI_URL = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"

QUESTIONS = [
    ScreeningQuestion(key="area", label="Where is the problem?", type="choice",
                      options=["Skin / coat", "Eyes", "Ears", "Mouth / teeth", "Stomach / digestion", "Breathing", "Legs / walking", "Other"]),
    ScreeningQuestion(key="duration", label="How long has it been going on?", type="choice",
                      options=["Less than a day", "1-3 days", "4-7 days", "More than a week"]),
    ScreeningQuestion(key="itching", label="Is your pet scratching, licking or rubbing the area?", type="choice", options=["Yes", "No"]),
    ScreeningQuestion(key="appetite", label="How is your pet eating?", type="choice", options=["Normal", "Eating less", "Not eating"]),
    ScreeningQuestion(key="energy", label="How active is your pet?", type="choice", options=["Normal", "Less active", "Very weak / lethargic"]),
    ScreeningQuestion(key="vomiting", label="Any vomiting or diarrhea?", type="choice", options=["Yes", "No"]),
    ScreeningQuestion(key="bleeding", label="Is there bleeding, an open wound or discharge?", type="choice", options=["Yes", "No"]),
    ScreeningQuestion(key="notes", label="Anything else you noticed?", type="text", options=[]),
]

# area -> [(condition, short description, keywords that make it more likely)]
KNOWLEDGE = {
    "Skin / coat": [
        ("Flea allergy dermatitis", "An allergic reaction to flea bites causing itchy, red skin.", {"itching"}),
        ("Hot spot (acute moist dermatitis)", "A painful, moist, inflamed patch that spreads quickly.", {"itching", "bleeding"}),
        ("Mange (mites)", "Mites in the skin causing hair loss, crusts and intense itching.", {"itching", "long"}),
        ("Ringworm (fungal infection)", "A contagious fungal infection causing round patches of hair loss.", {"long"}),
        ("Contact or food allergy", "Skin irritation from something touched or eaten.", {"itching"}),
    ],
    "Eyes": [
        ("Conjunctivitis", "Inflammation of the eye lining with redness and discharge.", {"bleeding"}),
        ("Corneal ulcer", "A scratch or sore on the eye surface; painful and needs prompt care.", {"itching"}),
        ("Cherry eye", "A swollen gland that pops out at the inner corner of the eye.", {"long"}),
    ],
    "Ears": [
        ("Ear infection (otitis externa)", "Bacterial or yeast infection with odour, redness and discharge.", {"itching", "bleeding"}),
        ("Ear mites", "Tiny parasites causing dark debris and intense head-shaking.", {"itching"}),
        ("Aural hematoma", "A blood-filled swelling of the ear flap from head-shaking.", {"long"}),
    ],
    "Mouth / teeth": [
        ("Dental disease / gingivitis", "Plaque and gum inflammation causing bad breath and pain.", {"long"}),
        ("Mouth ulcer or injury", "A sore or cut inside the mouth.", {"bleeding"}),
        ("Foreign object in the mouth", "Something stuck between teeth or in the gums.", {"appetite"}),
    ],
    "Stomach / digestion": [
        ("Gastroenteritis", "Inflammation of the stomach and intestines causing vomiting or diarrhea.", {"vomiting"}),
        ("Dietary indiscretion", "Upset stomach from eating something unusual.", {"vomiting"}),
        ("Intestinal parasites (worms)", "Worms causing soft stool, weight loss or a bloated belly.", {"long"}),
        ("Parvovirus (dogs, unvaccinated)", "A serious viral infection with severe vomiting and bloody diarrhea.", {"vomiting", "bleeding", "weak"}),
    ],
    "Breathing": [
        ("Upper respiratory infection", "Sneezing, nasal discharge and coughing from a viral or bacterial infection.", {"bleeding"}),
        ("Kennel cough (dogs)", "A contagious cough, often after contact with other dogs.", set()),
        ("Feline herpesvirus (cats)", "A common cat virus causing sneezing and eye discharge.", set()),
    ],
    "Legs / walking": [
        ("Sprain or soft-tissue injury", "A pulled muscle or ligament causing limping.", set()),
        ("Paw pad injury", "A cut, burn or thorn in the paw.", {"bleeding"}),
        ("Arthritis", "Joint stiffness and pain, common in older pets.", {"long"}),
    ],
    "Other": [
        ("General illness needing examination", "The signs don't point to one condition; a vet should examine your pet.", set()),
    ],
}
SPECIES_ONLY = {"Parvovirus (dogs, unvaccinated)": "dog", "Kennel cough (dogs)": "dog", "Feline herpesvirus (cats)": "cat"}


def questions() -> list[ScreeningQuestion]:
    return QUESTIONS


def create(
    db: Session, pet_id: int, answers_json: str, file: UploadFile, user: User
) -> ScreeningResponse:
    pet = pet_service.require_owned(db, pet_id, user)
    answers = _validate_answers(answers_json)
    image_url = save_upload(file, "screenings")

    result = None
    if settings.gemini_api_key:
        try:
            result = _ask_gemini(pet, answers, image_url, file.content_type or "image/jpeg")
        except Exception:
            logger.exception("Gemini screening failed; using the rule-based checker")
    if result is None:
        result = _rule_based(pet, answers)

    report = AiScreeningReport(
        pet_id=pet.id,
        owner_id=user.id,
        image_url=image_url,
        answers=answers,
        possible_conditions=[c.model_dump() for c in result["conditions"]],
        next_steps=result["next_steps"],
        urgency=result["urgency"],
        engine=result["engine"],
        created_at=utc_now(),
    )
    ai_screening_repository.save(db, report)

    top = ", ".join(c.name for c in result["conditions"][:3])
    health_record_repository.save(
        db,
        HealthRecord(
            pet_id=pet.id,
            record_type=RecordType.SCREENING,
            title=f"AI screening ({result['urgency']} urgency)",
            details=f"Possible: {top}. Not a medical diagnosis.",
            record_date=to_local(report.created_at).date(),
            attachment_url=image_url,
            created_by_id=user.id,
        ),
    )
    return to_response(report, pet.name)


def list_mine(db: Session, user: User, pet_id: int | None) -> list[ScreeningResponse]:
    names = {p.id: p.name for p in pet_repository.find_by_owner(db, user.id)}
    return [to_response(r, names.get(r.pet_id, "")) for r in ai_screening_repository.find_by_owner(db, user.id, pet_id)]


def find_one(db: Session, report_id: int, user: User) -> ScreeningResponse:
    report = ai_screening_repository.find_by_id(db, report_id)
    if report is None or report.owner_id != user.id:
        raise ResourceNotFoundError("Screening", report_id)
    pet = pet_repository.find_by_id(db, report.pet_id)
    return to_response(report, pet.name if pet else "")


def to_response(report: AiScreeningReport, pet_name: str) -> ScreeningResponse:
    return ScreeningResponse(
        id=report.id,
        pet_id=report.pet_id,
        pet_name=pet_name,
        image_url=report.image_url,
        answers=report.answers,
        possible_conditions=[PossibleCondition(**c) for c in report.possible_conditions],
        next_steps=report.next_steps,
        urgency=report.urgency,
        engine=report.engine,
        created_at=report.created_at,
    )


# ---------------------------------------------------------------------
# Input validation
# ---------------------------------------------------------------------
def _validate_answers(answers_json: str) -> dict[str, str]:
    try:
        raw = json.loads(answers_json or "{}")
    except json.JSONDecodeError as exc:
        raise BadRequestError("answers must be a JSON object") from exc
    if not isinstance(raw, dict):
        raise BadRequestError("answers must be a JSON object")
    answers: dict[str, str] = {}
    for q in QUESTIONS:
        value = str(raw.get(q.key, "")).strip()
        if q.type == "choice":
            if value not in q.options:
                raise BadRequestError(f"Please answer: {q.label}")
        else:
            value = value[:1000]
        answers[q.key] = value
    return answers


# ---------------------------------------------------------------------
# Gemini (free tier) - https://ai.google.dev/gemini-api/docs
# ---------------------------------------------------------------------
def _ask_gemini(pet: Pet, answers: dict[str, str], image_url: str, mime_type: str) -> dict | None:
    path = local_path(image_url)
    if path is None:
        return None
    image_b64 = base64.b64encode(path.read_bytes()).decode()
    facts = "\n".join(f"- {q.label} {answers[q.key] or '(not given)'}" for q in QUESTIONS)
    prompt = (
        "You are assisting a pet owner in Bangladesh with a preliminary, non-diagnostic "
        "screening of a visible health problem. Look at the photo and the answers.\n"
        f"Pet: {pet.species}{', ' + pet.breed if pet.breed else ''}, "
        f"age {pet_service.age_text(pet.birth_date) or 'unknown'}.\n"
        f"Owner's answers:\n{facts}\n\n"
        "Reply ONLY with JSON of this shape:\n"
        '{"possibleConditions":[{"name":"...","likelihood":"high|medium|low","description":"one sentence"}],'
        '"nextSteps":["short actionable step", "..."],"urgency":"low|medium|high"}\n'
        "List 2-5 conditions, most likely first, and 3-5 next steps. Use high urgency for "
        "anything that needs a vet today. Never claim certainty."
    )
    body = {
        "contents": [{"parts": [
            {"inline_data": {"mime_type": mime_type, "data": image_b64}},
            {"text": prompt},
        ]}],
        "generationConfig": {"responseMimeType": "application/json", "temperature": 0.2},
    }
    response = httpx.post(
        GEMINI_URL.format(model=settings.gemini_model),
        headers={"x-goog-api-key": settings.gemini_api_key},
        json=body,
        timeout=40,
    )
    response.raise_for_status()
    text = response.json()["candidates"][0]["content"]["parts"][0]["text"]
    data = json.loads(text)

    conditions = []
    for c in data.get("possibleConditions", [])[:5]:
        likelihood = str(c.get("likelihood", "low")).lower()
        conditions.append(PossibleCondition(
            name=str(c.get("name", "Unknown"))[:120],
            likelihood=likelihood if likelihood in {"high", "medium", "low"} else "low",
            description=str(c.get("description", ""))[:300],
        ))
    steps = [str(s)[:200] for s in data.get("nextSteps", [])][:6]
    urgency = str(data.get("urgency", "medium")).lower()
    if not conditions or not steps:
        return None
    # Red flags from the answers always win over the model's urgency.
    urgency = max(urgency if urgency in {"low", "medium", "high"} else "medium", _urgency(answers), key=_rank)
    return {"conditions": conditions, "next_steps": steps, "urgency": urgency, "engine": settings.gemini_model}


# ---------------------------------------------------------------------
# Rule-based fallback
# ---------------------------------------------------------------------
def _rule_based(pet: Pet, answers: dict[str, str]) -> dict:
    signals = set()
    if answers["itching"] == "Yes":
        signals.add("itching")
    if answers["bleeding"] == "Yes":
        signals.add("bleeding")
    if answers["vomiting"] == "Yes":
        signals.add("vomiting")
    if answers["duration"] in {"4-7 days", "More than a week"}:
        signals.add("long")
    if answers["appetite"] != "Normal":
        signals.add("appetite")
    if answers["energy"] == "Very weak / lethargic":
        signals.add("weak")

    species = pet.species.lower()
    scored = []
    for order, (name, description, boosters) in enumerate(KNOWLEDGE[answers["area"]]):
        only = SPECIES_ONLY.get(name)
        if only and only not in species:
            continue
        score = len(boosters & signals) * 2 - order * 0.5
        scored.append((score, name, description))
    scored.sort(key=lambda s: s[0], reverse=True)

    conditions = []
    for index, (score, name, description) in enumerate(scored[:4]):
        likelihood = "high" if index == 0 and score >= 2 else "medium" if score >= 0 else "low"
        conditions.append(PossibleCondition(name=name, likelihood=likelihood, description=description))

    urgency = _urgency(answers)
    steps = {
        "high": ["See a veterinarian today, or use Emergency mode to find an open clinic."],
        "medium": ["Book a vet appointment within the next 1-2 days."],
        "low": ["Monitor your pet for the next few days and book a check-up if it doesn't improve."],
    }[urgency]
    steps += [
        "Keep the area clean and stop your pet from licking or scratching it.",
        "Don't give human medicines; many are toxic to pets.",
        "Take clear photos daily to show the vet how it changes.",
    ]
    if "vomiting" in signals:
        steps.append("Offer small amounts of clean water often to prevent dehydration.")
    return {"conditions": conditions, "next_steps": steps, "urgency": urgency, "engine": "rules"}


def _urgency(answers: dict[str, str]) -> str:
    if (
        answers["appetite"] == "Not eating"
        or answers["energy"] == "Very weak / lethargic"
        or answers["bleeding"] == "Yes"
        or (answers["area"] == "Breathing" and answers["duration"] != "Less than a day")
        or (answers["vomiting"] == "Yes" and answers["appetite"] != "Normal")
    ):
        return "high"
    if answers["duration"] in {"4-7 days", "More than a week"} or answers["vomiting"] == "Yes" or answers["energy"] != "Normal":
        return "medium"
    return "low"


def _rank(level: str) -> int:
    return {"low": 0, "medium": 1, "high": 2}[level]
