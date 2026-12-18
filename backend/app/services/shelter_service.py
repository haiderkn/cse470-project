"""Animal shelter profiles and their verification by admins (F13)."""
from sqlalchemy.orm import Session

from app.core.exceptions import ForbiddenError, ResourceNotFoundError
from app.models.role import Role
from app.models.shelter import Shelter
from app.models.user import User
from app.models.verification_status import VerificationStatus
from app.repositories import shelter_repository
from app.services import notification_service
from app.views.adoption import ShelterRequest
from app.views.verification import VerificationRequest


def find_mine(db: Session, user: User) -> Shelter:
    return require_own(db, user)


def save_mine(db: Session, data: ShelterRequest, user: User) -> Shelter:
    if user.role != Role.SHELTER:
        raise ForbiddenError("Only shelter accounts can create a shelter profile")
    shelter = shelter_repository.find_by_user(db, user.id) or Shelter(user_id=user.id)
    shelter.name = data.name.strip()
    shelter.registration_number = data.registration_number.strip()
    shelter.address = data.address.strip()
    shelter.area = data.area.strip()
    shelter.phone = data.phone.strip()
    shelter.description = data.description
    if shelter.verification_status == VerificationStatus.REJECTED:
        shelter.verification_status = VerificationStatus.PENDING  # edited after rejection: review again
    return shelter_repository.save(db, shelter)


def find_all_for_admin(db: Session) -> list[Shelter]:
    return shelter_repository.find_all(db)


def verify(db: Session, shelter_id: int, data: VerificationRequest) -> Shelter:
    shelter = shelter_repository.find_by_id(db, shelter_id)
    if shelter is None:
        raise ResourceNotFoundError("Shelter", shelter_id)
    shelter.verification_status = data.status
    shelter_repository.save(db, shelter)
    message = f"Your shelter '{shelter.name}' is now {data.status.value.lower()}."
    if data.note:
        message += f" Note from admin: {data.note}"
    notification_service.notify(db, shelter.user_id, "Shelter verification", message, "/shelter", email=True)
    return shelter


def require_own(db: Session, user: User) -> Shelter:
    shelter = shelter_repository.find_by_user(db, user.id)
    if shelter is None:
        raise ResourceNotFoundError("Shelter profile for user", user.id)
    return shelter


def require_verified_own(db: Session, user: User) -> Shelter:
    shelter = require_own(db, user)
    if shelter.verification_status != VerificationStatus.VERIFIED:
        raise ForbiddenError("Your shelter must be verified by an admin before publishing pets")
    return shelter
