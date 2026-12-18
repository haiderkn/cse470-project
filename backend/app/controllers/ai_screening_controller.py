from fastapi import Depends, File, Form, Query, UploadFile
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.models.user import User
from app.services import ai_screening_service
from app.views.ai_screening import ScreeningQuestion, ScreeningResponse


def get_questions(_: User = Depends(get_current_user)) -> list[ScreeningQuestion]:
    return ai_screening_service.questions()


def create_screening(
    pet_id: int = Form(alias="petId"),
    answers: str = Form(description='JSON object, e.g. {"area": "Skin / coat", ...}'),
    photo: UploadFile = File(...),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> ScreeningResponse:
    """Upload a photo + answers and get possible conditions (not a diagnosis)."""
    return ai_screening_service.create(db, pet_id, answers, photo, user)


def list_screenings(
    pet_id: int | None = Query(default=None, alias="petId"),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> list[ScreeningResponse]:
    return ai_screening_service.list_mine(db, user, pet_id)


def get_screening(
    screening_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)
) -> ScreeningResponse:
    return ai_screening_service.find_one(db, screening_id, user)
