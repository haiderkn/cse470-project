"""Maruf Hossain: AI screening (F6), e-prescription (F7), care plans (F8), profiles (F9), records (F10)."""
import json
from datetime import datetime, timedelta, timezone

from app.core import database
from app.models.care_task import CareTask
from app.services import ai_screening_service, care_task_service
from tests.conftest import register
from tests.test_vet_consultation import add_pet, setup_vet, slots

ANSWERS = {
    "area": "Skin / coat", "duration": "4-7 days", "itching": "Yes", "appetite": "Normal",
    "energy": "Normal", "vomiting": "No", "bleeding": "No", "notes": "Red patch near tail",
}


def test_owner_profile_and_pets(client, png):
    owner = register(client, "owner@example.com")
    profile = client.put("/api/users/me", headers=owner, json={
        "name": "Owner One", "phone": "01711111111", "area": "Mirpur", "latitude": 23.80, "longitude": 90.36,
    })
    assert profile.status_code == 200 and profile.json()["area"] == "Mirpur"

    created = client.post("/api/pets", headers=owner, json={
        "name": "Milo", "species": "dog", "breed": "Local", "sex": "MALE", "birthDate": "2023-01-15", "weightKg": 12.5,
    })
    assert created.status_code == 201
    pet = created.json()
    assert pet["species"] == "Dog" and pet["ageText"] and pet["isMine"]

    photo = client.post(f"/api/pets/{pet['id']}/photo", headers=owner, files={"file": ("m.png", png, "image/png")})
    assert photo.status_code == 200 and photo.json()["photoUrl"].startswith("/api/uploads/pets/")
    bad = client.post(f"/api/pets/{pet['id']}/photo", headers=owner, files={"file": ("x.txt", b"hi", "text/plain")})
    assert bad.status_code == 400

    stranger = register(client, "stranger@example.com")
    assert client.get(f"/api/pets/{pet['id']}", headers=stranger).status_code == 404
    future = client.post("/api/pets", headers=owner, json={"name": "X", "species": "Cat", "birthDate": "2999-01-01"})
    assert future.status_code == 422


def test_health_records_and_allergies(client):
    owner = register(client, "owner@example.com")
    pet_id = add_pet(client, owner)
    for record in (
        {"petId": pet_id, "recordType": "VACCINATION", "title": "Rabies dose 1", "recordDate": "2026-01-10"},
        {"petId": pet_id, "recordType": "ALLERGY", "title": "Chicken", "recordDate": "2026-02-01"},
    ):
        assert client.post("/api/health-records", headers=owner, json=record).status_code == 201
    records = client.get("/api/health-records", headers=owner, params={"petId": pet_id}).json()
    assert [r["title"] for r in records] == ["Chicken", "Rabies dose 1"]
    assert client.get(f"/api/pets/{pet_id}", headers=owner).json()["allergies"] == ["Chicken"]
    only = client.get("/api/health-records", headers=owner, params={"petId": pet_id, "type": "VACCINATION"}).json()
    assert len(only) == 1


def test_care_plan_repeat_overdue_and_reminders(client):
    owner = register(client, "owner@example.com")
    pet_id = add_pet(client, owner)
    past = (datetime.now(timezone.utc) - timedelta(hours=3)).isoformat()
    task = client.post("/api/care-tasks", headers=owner, json={
        "petId": pet_id, "taskType": "MEDICATION", "title": "Deworming tablet",
        "dueAt": past, "repeat": "MONTHLY", "remindInApp": True,
    }).json()
    assert task["state"] == "OVERDUE"
    assert client.get("/api/care-tasks/due", headers=owner).json()[0]["id"] == task["id"]

    with database.SessionLocal() as db:
        assert care_task_service.send_due_reminders(db) == 1
        assert care_task_service.send_due_reminders(db) == 0  # once per occurrence
    titles = [n["title"] for n in client.get("/api/notifications", headers=owner).json()]
    assert "Overdue: Deworming tablet" in titles

    done = client.post(f"/api/care-tasks/{task['id']}/complete", headers=owner).json()
    assert done["active"] and done["state"] == "UPCOMING"
    assert datetime.fromisoformat(done["dueAt"]) > datetime.now(timezone.utc) + timedelta(days=20)

    once = client.post("/api/care-tasks", headers=owner, json={
        "petId": pet_id, "taskType": "GROOMING", "title": "Bath", "dueAt": past,
    }).json()
    assert client.post(f"/api/care-tasks/{once['id']}/complete", headers=owner).json()["state"] == "DONE"


def test_monthly_repeat_keeps_end_of_month():
    jan31 = datetime(2026, 1, 31, 4, 0, tzinfo=timezone.utc)
    nxt = care_task_service.next_occurrence(jan31, care_task_service.Repeat.MONTHLY)
    assert (nxt.month, nxt.day) == (2, 28)


def test_prescription_requires_vet_with_appointment_and_creates_reminders(client):
    vet, provider_id, package_id = setup_vet(client)
    owner = register(client, "owner@example.com")
    pet_id = add_pet(client, owner)
    body = {
        "petId": pet_id, "diagnosis": "Otitis externa", "instructions": "After food",
        "items": [{"medication": "Ear drops", "dosage": "3 drops", "timesPerDay": 2, "durationDays": 5}],
    }
    assert client.post("/api/prescriptions", headers=vet, json=body).status_code == 404  # no appointment yet
    assert client.post("/api/prescriptions", headers=owner, json=body).status_code == 403  # not a vet

    start = slots(client, owner, provider_id, package_id)[0]["start"]
    client.post("/api/appointments", headers=owner, json={"providerId": provider_id, "packageId": package_id, "start": start, "petId": pet_id})
    created = client.post("/api/prescriptions", headers=vet, json=body)
    assert created.status_code == 201
    rx = created.json()

    tasks = client.get("/api/care-tasks", headers=owner, params={"petId": pet_id}).json()
    assert len(tasks) == 2 and all(t["repeat"] == "DAILY" and t["prescriptionId"] == rx["id"] for t in tasks)
    records = client.get("/api/health-records", headers=owner, params={"petId": pet_id}).json()
    assert records[0]["recordType"] == "PRESCRIPTION" and records[0]["prescriptionId"] == rx["id"]

    pdf = client.get(f"/api/prescriptions/{rx['id']}/pdf", headers=owner)
    assert pdf.status_code == 200 and pdf.content.startswith(b"%PDF")
    assert client.get("/api/prescriptions", headers=owner, params={"petId": pet_id}).json()[0]["diagnosis"] == "Otitis externa"


def test_ai_screening_rule_based_with_disclaimer(client, png):
    owner = register(client, "owner@example.com")
    pet_id = add_pet(client, owner)
    questions = client.get("/api/screenings/questions", headers=owner).json()
    assert {q["key"] for q in questions} == set(ANSWERS)

    r = client.post("/api/screenings", headers=owner, data={"petId": str(pet_id), "answers": json.dumps(ANSWERS)},
                    files={"photo": ("skin.png", png, "image/png")})
    assert r.status_code == 201, r.text
    result = r.json()
    assert result["engine"] == "rules" and result["urgency"] == "medium"
    assert "not a medical diagnosis" in result["disclaimer"]
    assert result["possibleConditions"][0]["name"] in {"Flea allergy dermatitis", "Mange (mites)", "Hot spot (acute moist dermatitis)"}
    records = client.get("/api/health-records", headers=owner, params={"petId": pet_id}).json()
    assert records[0]["recordType"] == "SCREENING"

    urgent = {**ANSWERS, "appetite": "Not eating"}
    r = client.post("/api/screenings", headers=owner, data={"petId": str(pet_id), "answers": json.dumps(urgent)},
                    files={"photo": ("skin.png", png, "image/png")})
    assert r.json()["urgency"] == "high"
    missing = client.post("/api/screenings", headers=owner, data={"petId": str(pet_id), "answers": "{}"},
                          files={"photo": ("skin.png", png, "image/png")})
    assert missing.status_code == 400


def test_ai_screening_uses_gemini_when_configured(client, png, monkeypatch):
    owner = register(client, "owner@example.com")
    pet_id = add_pet(client, owner)
    monkeypatch.setattr(ai_screening_service.settings, "gemini_api_key", "test-key")

    class FakeResponse:
        def raise_for_status(self):
            pass

        def json(self):
            text = json.dumps({
                "possibleConditions": [{"name": "Ringworm", "likelihood": "high", "description": "Fungal."}],
                "nextSteps": ["See a vet"], "urgency": "low",
            })
            return {"candidates": [{"content": {"parts": [{"text": text}]}}]}

    calls = {}

    def fake_post(url, headers, json, timeout):
        calls["url"], calls["key"] = url, headers["x-goog-api-key"]
        return FakeResponse()

    monkeypatch.setattr(ai_screening_service.httpx, "post", fake_post)
    r = client.post("/api/screenings", headers=owner, data={"petId": str(pet_id), "answers": json.dumps(ANSWERS)},
                    files={"photo": ("skin.png", png, "image/png")})
    body = r.json()
    assert body["engine"] == ai_screening_service.settings.gemini_model
    assert body["possibleConditions"][0]["name"] == "Ringworm"
    assert body["urgency"] == "medium"  # the 4-7 day answer raises the model's "low"
    assert calls["key"] == "test-key" and ":generateContent" in calls["url"]


def test_reminder_lead_time_for_vaccination(client):
    owner = register(client, "owner@example.com")
    pet_id = add_pet(client, owner)
    soon = (datetime.now(timezone.utc) + timedelta(hours=20)).isoformat()
    client.post("/api/care-tasks", headers=owner, json={"petId": pet_id, "taskType": "VACCINATION", "title": "Rabies", "dueAt": soon})
    client.post("/api/care-tasks", headers=owner, json={"petId": pet_id, "taskType": "OTHER", "title": "Walk", "dueAt": soon})
    with database.SessionLocal() as db:
        assert care_task_service.send_due_reminders(db) == 1  # vaccination reminds a day ahead
        reminded = db.query(CareTask).filter(CareTask.reminded_for.is_not(None)).one()
        assert reminded.title == "Rabies"
