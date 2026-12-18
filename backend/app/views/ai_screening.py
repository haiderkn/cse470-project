from datetime import datetime

from app.views.auth import CamelModel

DISCLAIMER = (
    "This is not a medical diagnosis. The results are suggestions from an automated "
    "system and may be wrong. Please consult a qualified veterinarian."
)


class ScreeningQuestion(CamelModel):
    key: str
    label: str
    type: str  # "choice" or "text"
    options: list[str]


class PossibleCondition(CamelModel):
    name: str
    likelihood: str  # high / medium / low
    description: str


class ScreeningResponse(CamelModel):
    id: int
    pet_id: int
    pet_name: str
    image_url: str
    answers: dict[str, str]
    possible_conditions: list[PossibleCondition]
    next_steps: list[str]
    urgency: str
    engine: str
    disclaimer: str = DISCLAIMER
    created_at: datetime
