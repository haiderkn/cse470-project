from fastapi import Depends, File, UploadFile
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.models.user import User
from app.services import pet_service
from app.views.pet import PetRequest, PetResponse


def list_my_pets(db: Session = Depends(get_db), user: User = Depends(get_current_user)) -> list[PetResponse]:
    return pet_service.list_mine(db, user)


def get_pet(pet_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)) -> PetResponse:
    """Owners, and vets/groomers who have an appointment for the pet."""
    return pet_service.find_one(db, pet_id, user)


def create_pet(
    data: PetRequest, db: Session = Depends(get_db), user: User = Depends(get_current_user)
) -> PetResponse:
    return pet_service.create(db, data, user)


def update_pet(
    pet_id: int, data: PetRequest, db: Session = Depends(get_db), user: User = Depends(get_current_user)
) -> PetResponse:
    return pet_service.update(db, pet_id, data, user)


def upload_photo(
    pet_id: int,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> PetResponse:
    return pet_service.upload_photo(db, pet_id, file, user)


def delete_pet(pet_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)) -> None:
    pet_service.delete(db, pet_id, user)
