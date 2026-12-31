from datetime import date

from fastapi import Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import get_current_user, require_roles
from app.models.role import Role
from app.models.service_package import ServicePackage, ServiceType
from app.models.user import User
from app.services import appointment_service, provider_service
from app.views.appointment import AppointmentResponse
from app.views.provider import (
    AvailabilityRuleView,
    ProviderDetailResponse,
    ProviderProfileRequest,
    ProviderSummaryResponse,
    ServicePackageRequest,
    SlotResponse,
)
from app.views.verification import VerificationRequest


def search_providers(
    q: str | None = Query(default=None, description="Name, clinic, area or specialization"),
    type: Role | None = Query(default=None, description="VET or GROOMER"),
    service: ServiceType | None = None,
    area: str | None = None,
    sort: str = Query(default="rating", pattern="^(rating|price_asc|price_desc)$"),
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
) -> list[ProviderSummaryResponse]:
    """Verified vets and groomers, with rating and starting price for comparing."""
    return provider_service.search(db, q, type, service, area, sort)


def get_provider(
    provider_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)
) -> ProviderDetailResponse:
    return provider_service.find_one(db, provider_id, user)


def get_slots(
    provider_id: int,
    package_id: int = Query(alias="packageId"),
    start_date: date | None = Query(default=None, alias="from", description="YYYY-MM-DD, default today"),
    days: int = Query(default=7, ge=1, le=31),
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
) -> list[SlotResponse]:
    """Time slots for one package; booked ones have available=false."""
    return provider_service.get_slots(db, provider_id, package_id, start_date, days)


def my_profile(db: Session = Depends(get_db), user: User = Depends(get_current_user)) -> ProviderDetailResponse:
    """404 if this user hasn't set up a provider profile yet."""
    return provider_service.find_mine(db, user)


def save_my_profile(
    data: ProviderProfileRequest, db: Session = Depends(get_db), user: User = Depends(get_current_user)
) -> ProviderDetailResponse:
    return provider_service.save_mine(db, data, user)


def my_availability(
    db: Session = Depends(get_db), user: User = Depends(get_current_user)
) -> list[AvailabilityRuleView]:
    return provider_service.get_availability(db, user)


def save_my_availability(
    rules: list[AvailabilityRuleView], db: Session = Depends(get_db), user: User = Depends(get_current_user)
) -> list[AvailabilityRuleView]:
    """Replace the whole weekly schedule."""
    return provider_service.save_availability(db, rules, user)


def create_package(
    data: ServicePackageRequest, db: Session = Depends(get_db), user: User = Depends(get_current_user)
) -> ServicePackage:
    return provider_service.create_package(db, data, user)


def update_package(
    package_id: int,
    data: ServicePackageRequest,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> ServicePackage:
    return provider_service.update_package(db, package_id, data, user)


def delete_package(
    package_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)
) -> None:
    provider_service.delete_package(db, package_id, user)


def my_practice_appointments(
    db: Session = Depends(get_db), user: User = Depends(get_current_user)
) -> list[AppointmentResponse]:
    return appointment_service.find_for_my_practice(db, user)


def all_providers_admin(
    db: Session = Depends(get_db), _: User = Depends(require_roles(Role.ADMIN))
) -> list[ProviderSummaryResponse]:
    return provider_service.find_all_for_admin(db)


def verify_provider(
    provider_id: int,
    data: VerificationRequest,
    db: Session = Depends(get_db),
    _: User = Depends(require_roles(Role.ADMIN)),
) -> ProviderDetailResponse:
    return provider_service.verify(db, provider_id, data)
