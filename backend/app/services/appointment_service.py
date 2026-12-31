"""Business logic for booking, rescheduling and cancelling appointments (F1).

Rules:
- Only verified providers can be booked, and only at a slot from their weekly hours.
- No double booking: the provider row is locked while checking for overlaps.
- No cancelling or rescheduling within 2 hours of the start.
"""
from datetime import datetime, timedelta

from sqlalchemy.orm import Session

from app.core.exceptions import BadRequestError, ConflictError, ForbiddenError, ResourceNotFoundError
from app.core.timeutils import as_utc, to_local, utc_now
from app.models.appointment import Appointment, AppointmentStatus
from app.models.provider_profile import ProviderProfile
from app.models.role import Role
from app.models.service_package import ServiceType
from app.models.user import User
from app.models.verification_status import VerificationStatus
from app.repositories import appointment_repository, pet_repository, provider_repository
from app.services import notification_service, provider_service
from app.views.appointment import (
    AppointmentOwner,
    AppointmentPackage,
    AppointmentProvider,
    AppointmentResponse,
    BookAppointmentRequest,
    RescheduleRequest,
)

CHANGE_CUTOFF = timedelta(hours=2)


def book(db: Session, data: BookAppointmentRequest, user: User) -> AppointmentResponse:
    profile = provider_repository.find_by_id_for_update(db, data.provider_id)
    if profile is None:
        raise ResourceNotFoundError("Provider", data.provider_id)
    if profile.verification_status != VerificationStatus.VERIFIED:
        raise BadRequestError("This provider hasn't been verified yet")
    if profile.user_id == user.id:
        raise BadRequestError("You can't book an appointment with yourself")

    package = provider_repository.find_package(db, data.package_id)
    if package is None or package.provider_id != profile.id or not package.active:
        raise ResourceNotFoundError("Service package", data.package_id)

    pet_id, pet_name = _resolve_pet(db, data, user)
    start = as_utc(data.start)
    end = start + timedelta(minutes=package.duration_minutes)
    _check_slot(db, profile, package.duration_minutes, start, end)

    appointment = Appointment(
        owner_id=user.id,
        provider_id=profile.id,
        package_id=package.id,
        pet_id=pet_id,
        pet_name=pet_name,
        notes=data.notes,
        start_at=start,
        end_at=end,
        price=package.price,
        status=AppointmentStatus.BOOKED,
    )
    appointment_repository.save(db, appointment)  # commit releases the lock
    notification_service.notify(
        db,
        profile.user_id,
        "New booking",
        f"{user.name} booked {package.name} for {pet_name} on {_when(start)}.",
        "/provider/schedule",
    )
    return to_response(appointment)


def find_mine(db: Session, user: User) -> list[AppointmentResponse]:
    return [to_response(a) for a in appointment_repository.find_by_owner(db, user.id)]


def find_for_my_practice(db: Session, user: User) -> list[AppointmentResponse]:
    profile = provider_service.require_own_profile(db, user)
    return [to_response(a) for a in appointment_repository.find_by_provider(db, profile.id)]


def find_one(db: Session, appointment_id: int, user: User) -> AppointmentResponse:
    return to_response(require_participant(db, appointment_id, user))


def reschedule(
    db: Session, appointment_id: int, data: RescheduleRequest, user: User
) -> AppointmentResponse:
    appointment = _require_own_booked(db, appointment_id, user)
    _check_cutoff(appointment, "rescheduled")
    profile = provider_repository.find_by_id_for_update(db, appointment.provider_id)
    start = as_utc(data.start)
    end = start + timedelta(minutes=appointment.package.duration_minutes)
    _check_slot(db, profile, appointment.package.duration_minutes, start, end, exclude_id=appointment.id)

    old_start = as_utc(appointment.start_at)
    appointment.start_at = start
    appointment.end_at = end
    appointment_repository.save(db, appointment)
    notification_service.notify(
        db,
        profile.user_id,
        "Appointment rescheduled",
        f"{user.name} moved {appointment.pet_name}'s visit from {_when(old_start)} to {_when(start)}.",
        "/provider/schedule",
    )
    return to_response(appointment)


def cancel(db: Session, appointment_id: int, user: User) -> AppointmentResponse:
    appointment = require_participant(db, appointment_id, user)
    if appointment.status != AppointmentStatus.BOOKED:
        raise BadRequestError("Only booked appointments can be cancelled")
    _check_cutoff(appointment, "cancelled")
    appointment.status = AppointmentStatus.CANCELLED
    appointment.cancelled_at = utc_now()
    appointment_repository.save(db, appointment)

    cancelled_by_owner = appointment.owner_id == user.id
    notify_user = appointment.provider.user_id if cancelled_by_owner else appointment.owner_id
    notification_service.notify(
        db,
        notify_user,
        "Appointment cancelled",
        f"The appointment for {appointment.pet_name} on {_when(appointment.start_at)} was cancelled by {user.name}.",
        "/provider/schedule" if cancelled_by_owner else "/appointments",
        email=not cancelled_by_owner,
    )
    return to_response(appointment)


def complete(db: Session, appointment_id: int, user: User) -> AppointmentResponse:
    appointment = require_participant(db, appointment_id, user)
    if appointment.provider.user_id != user.id:
        raise ForbiddenError("Only the provider can mark an appointment as completed")
    if appointment.status != AppointmentStatus.BOOKED:
        raise BadRequestError("Only booked appointments can be completed")
    if as_utc(appointment.start_at) > utc_now():
        raise BadRequestError("The appointment hasn't started yet")
    appointment.status = AppointmentStatus.COMPLETED
    appointment_repository.save(db, appointment)
    notification_service.notify(
        db,
        appointment.owner_id,
        "Visit completed",
        f"{appointment.package.name} for {appointment.pet_name} is complete. You can now leave a review.",
        f"/providers/{appointment.provider_id}",
    )
    return to_response(appointment)


def require_participant(db: Session, appointment_id: int, user: User) -> Appointment:
    """The owner, the provider, or an admin may see an appointment."""
    appointment = appointment_repository.find_by_id(db, appointment_id)
    if appointment is None:
        raise ResourceNotFoundError("Appointment", appointment_id)
    allowed = {appointment.owner_id, appointment.provider.user_id}
    if user.id not in allowed and user.role != Role.ADMIN:
        raise ResourceNotFoundError("Appointment", appointment_id)
    return appointment


def can_change(appointment: Appointment) -> bool:
    return (
        appointment.status == AppointmentStatus.BOOKED
        and as_utc(appointment.start_at) - utc_now() > CHANGE_CUTOFF
    )


def to_response(appointment: Appointment) -> AppointmentResponse:
    package = appointment.package
    return AppointmentResponse(
        id=appointment.id,
        start=as_utc(appointment.start_at),
        end=as_utc(appointment.end_at),
        status=appointment.status,
        pet_id=appointment.pet_id,
        pet_name=appointment.pet_name,
        notes=appointment.notes,
        price=float(appointment.price),
        is_online=package.service_type == ServiceType.ONLINE,
        can_change=can_change(appointment),
        consultation_notes=appointment.consultation_notes,
        provider=AppointmentProvider(
            id=appointment.provider.id,
            name=appointment.provider.user.name,
            type=appointment.provider.provider_type,
        ),
        package=AppointmentPackage(
            id=package.id,
            name=package.name,
            service_type=package.service_type,
            duration_minutes=package.duration_minutes,
            price=float(package.price),
        ),
        owner=AppointmentOwner(
            id=appointment.owner.id, name=appointment.owner.name, phone=appointment.owner.phone
        ),
        created_at=appointment.created_at,
    )


# ---- helpers ----
def _resolve_pet(db: Session, data: BookAppointmentRequest, user: User) -> tuple[int | None, str]:
    if data.pet_id is not None:
        pet = pet_repository.find_by_id(db, data.pet_id)
        if pet is None or pet.owner_id != user.id:
            raise ResourceNotFoundError("Pet", data.pet_id)
        return pet.id, pet.name
    if not data.pet_name or not data.pet_name.strip():
        raise BadRequestError("Choose one of your pets or enter the pet's name")
    return None, data.pet_name.strip()


def _check_slot(
    db: Session,
    profile: ProviderProfile,
    duration_minutes: int,
    start: datetime,
    end: datetime,
    exclude_id: int | None = None,
) -> None:
    if start <= utc_now():
        raise BadRequestError("Please pick a time in the future")
    rules = provider_repository.find_rules(db, profile.id)
    if not provider_service.is_valid_slot(rules, duration_minutes, start):
        raise BadRequestError("The provider is not available at that time")
    if appointment_repository.has_overlap(db, profile.id, start, end, exclude_id):
        raise ConflictError("That time slot was just booked by someone else. Please pick another.")


def _check_cutoff(appointment: Appointment, action: str) -> None:
    if as_utc(appointment.start_at) - utc_now() <= CHANGE_CUTOFF:
        raise BadRequestError(f"Appointments can't be {action} within 2 hours of the start time")


def _require_own_booked(db: Session, appointment_id: int, user: User) -> Appointment:
    appointment = appointment_repository.find_by_id(db, appointment_id)
    if appointment is None or appointment.owner_id != user.id:
        raise ResourceNotFoundError("Appointment", appointment_id)
    if appointment.status != AppointmentStatus.BOOKED:
        raise BadRequestError("Only booked appointments can be rescheduled")
    return appointment


def _when(moment: datetime) -> str:
    return to_local(moment).strftime("%a %d %b, %I:%M %p")
