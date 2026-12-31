"""Business logic for clinic profiles (F4) and opening hours (used by F11)."""
from datetime import datetime

from sqlalchemy.orm import Session

from app.core.exceptions import ForbiddenError, ResourceNotFoundError
from app.core.timeutils import to_local, utc_now
from app.models.clinic import Clinic
from app.models.role import Role
from app.models.user import User
from app.models.verification_status import VerificationStatus
from app.repositories import clinic_repository
from app.services import notification_service
from app.views.clinic import ClinicRequest, ClinicResponse
from app.views.verification import VerificationRequest

CLINIC_MANAGER_ROLES = {Role.VET, Role.GROOMER, Role.ADMIN}


def js_day(moment: datetime) -> int:
    """Day of week as 0 = Sunday ... 6 = Saturday, in local time."""
    return (to_local(moment).weekday() + 1) % 7


def is_open_at(clinic: Clinic, moment: datetime) -> bool:
    if clinic.is_24_hours:
        return True
    local = to_local(moment)
    day = (local.weekday() + 1) % 7
    now_hhmm = local.strftime("%H:%M")
    return any(
        h.get("dayOfWeek") == day and h.get("open", "") <= now_hhmm < h.get("close", "")
        for h in clinic.opening_hours or []
    )


def to_response(clinic: Clinic, at: datetime | None = None) -> ClinicResponse:
    response = ClinicResponse.model_validate(clinic)
    response.open_now = is_open_at(clinic, at or utc_now())
    return response


def search(db: Session, q: str | None, area: str | None, open_now: bool) -> list[ClinicResponse]:
    now = utc_now()
    clinics = clinic_repository.search(db, q=q, area=area)
    responses = [to_response(c, now) for c in clinics]
    return [r for r in responses if r.open_now] if open_now else responses


def find_one(db: Session, clinic_id: int, user: User) -> ClinicResponse:
    clinic = _require(db, clinic_id)
    visible = (
        clinic.verification_status == VerificationStatus.VERIFIED
        or clinic.owner_id == user.id
        or user.role == Role.ADMIN
    )
    if not visible:
        raise ResourceNotFoundError("Clinic", clinic_id)
    return to_response(clinic)


def find_mine(db: Session, user: User) -> list[ClinicResponse]:
    return [to_response(c) for c in clinic_repository.find_by_owner(db, user.id)]


def find_all_for_admin(db: Session) -> list[ClinicResponse]:
    return [to_response(c) for c in clinic_repository.find_all(db)]


def create(db: Session, data: ClinicRequest, user: User) -> ClinicResponse:
    if user.role not in CLINIC_MANAGER_ROLES:
        raise ForbiddenError("Only vets and groomers can register a clinic")
    clinic = Clinic(owner_id=user.id)
    _apply(clinic, data)
    return to_response(clinic_repository.save(db, clinic))


def update(db: Session, clinic_id: int, data: ClinicRequest, user: User) -> ClinicResponse:
    clinic = _require(db, clinic_id)
    if clinic.owner_id != user.id and user.role != Role.ADMIN:
        raise ForbiddenError("You can only edit your own clinic")
    _apply(clinic, data)
    return to_response(clinic_repository.save(db, clinic))


def verify(db: Session, clinic_id: int, data: VerificationRequest) -> ClinicResponse:
    clinic = _require(db, clinic_id)
    clinic.verification_status = data.status
    clinic_repository.save(db, clinic)
    message = f"Your clinic '{clinic.name}' is now {data.status.value.lower()}."
    if data.note:
        message += f" Note from admin: {data.note}"
    notification_service.notify(db, clinic.owner_id, "Clinic verification", message, "/provider/schedule")
    return to_response(clinic)


def _apply(clinic: Clinic, data: ClinicRequest) -> None:
    clinic.name = data.name.strip()
    clinic.address = data.address.strip()
    clinic.area = data.area.strip()
    clinic.phone = data.phone
    clinic.latitude = data.latitude
    clinic.longitude = data.longitude
    clinic.opening_hours = [h.model_dump(by_alias=True) for h in data.opening_hours]
    clinic.is_24_hours = data.is_24_hours
    clinic.has_emergency = data.has_emergency
    clinic.services = data.services
    clinic.description = data.description


def _require(db: Session, clinic_id: int) -> Clinic:
    clinic = clinic_repository.find_by_id(db, clinic_id)
    if clinic is None:
        raise ResourceNotFoundError("Clinic", clinic_id)
    return clinic
