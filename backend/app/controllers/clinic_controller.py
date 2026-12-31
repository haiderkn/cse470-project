from fastapi import Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import get_current_user, require_roles
from app.models.role import Role
from app.models.user import User
from app.services import clinic_service
from app.views.clinic import ClinicRequest, ClinicResponse
from app.views.verification import VerificationRequest


def search_clinics(
    q: str | None = Query(default=None, description="Name, service or area"),
    area: str | None = None,
    open_now: bool = Query(default=False, alias="openNow"),
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
) -> list[ClinicResponse]:
    """Verified clinics only."""
    return clinic_service.search(db, q, area, open_now)


def get_clinic(
    clinic_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)
) -> ClinicResponse:
    return clinic_service.find_one(db, clinic_id, user)


def my_clinics(db: Session = Depends(get_db), user: User = Depends(get_current_user)) -> list[ClinicResponse]:
    return clinic_service.find_mine(db, user)


def create_clinic(
    data: ClinicRequest, db: Session = Depends(get_db), user: User = Depends(get_current_user)
) -> ClinicResponse:
    return clinic_service.create(db, data, user)


def update_clinic(
    clinic_id: int,
    data: ClinicRequest,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> ClinicResponse:
    return clinic_service.update(db, clinic_id, data, user)


def all_clinics_admin(
    db: Session = Depends(get_db), _: User = Depends(require_roles(Role.ADMIN))
) -> list[ClinicResponse]:
    return clinic_service.find_all_for_admin(db)


def verify_clinic(
    clinic_id: int,
    data: VerificationRequest,
    db: Session = Depends(get_db),
    _: User = Depends(require_roles(Role.ADMIN)),
) -> ClinicResponse:
    return clinic_service.verify(db, clinic_id, data)
