from fastapi import Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import get_current_user, require_roles
from app.models.role import Role
from app.models.shelter import Shelter
from app.models.user import User
from app.services import shelter_service
from app.views.adoption import ShelterRequest
from app.views.verification import VerificationRequest


def my_shelter(db: Session = Depends(get_db), user: User = Depends(get_current_user)) -> Shelter:
    """404 until the shelter profile is created."""
    return shelter_service.find_mine(db, user)


def save_my_shelter(
    data: ShelterRequest, db: Session = Depends(get_db), user: User = Depends(get_current_user)
) -> Shelter:
    return shelter_service.save_mine(db, data, user)


def all_shelters_admin(db: Session = Depends(get_db), _: User = Depends(require_roles(Role.ADMIN))) -> list[Shelter]:
    return shelter_service.find_all_for_admin(db)


def verify_shelter(
    shelter_id: int,
    data: VerificationRequest,
    db: Session = Depends(get_db),
    _: User = Depends(require_roles(Role.ADMIN)),
) -> Shelter:
    return shelter_service.verify(db, shelter_id, data)
