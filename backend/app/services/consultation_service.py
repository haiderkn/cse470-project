"""Business logic for one-to-one video consultations (F2).

Only the pet owner and the vet of an ONLINE appointment can join, and only from
a few minutes before the start until a while after the end.
"""
from datetime import date, timedelta

from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.exceptions import BadRequestError, ForbiddenError
from app.core.timeutils import as_utc, to_local, utc_now
from app.models.appointment import Appointment, AppointmentStatus
from app.models.health_record import HealthRecord, RecordType
from app.models.service_package import ServiceType
from app.models.user import User
from app.repositories import appointment_repository, health_record_repository
from app.services import appointment_service, notification_service
from app.views.consultation import ConsultationNotesRequest, ConsultationRoomResponse, IceServer


def ice_servers() -> list[IceServer]:
    """STUN always; Metered TURN relay when TURN_USERNAME/TURN_PASSWORD are set."""
    servers = [IceServer(urls="stun:stun.l.google.com:19302")]
    if settings.turn_username and settings.turn_password:
        login = {"username": settings.turn_username, "credential": settings.turn_password}
        servers += [
            IceServer(urls="stun:stun.relay.metered.ca:80"),
            IceServer(urls="turn:global.relay.metered.ca:80", **login),
            IceServer(urls="turn:global.relay.metered.ca:80?transport=tcp", **login),
            IceServer(urls="turn:global.relay.metered.ca:443", **login),
            IceServer(urls="turns:global.relay.metered.ca:443?transport=tcp", **login),
        ]
    return servers


def room(db: Session, appointment_id: int, user: User) -> ConsultationRoomResponse:
    appointment = appointment_service.require_participant(db, appointment_id, user)
    can_join, reason = join_check(appointment, user)
    opens, closes = _window(appointment)
    return ConsultationRoomResponse(
        appointment_id=appointment.id,
        my_role="PROVIDER" if appointment.provider.user_id == user.id else "OWNER",
        owner_name=appointment.owner.name,
        provider_name=appointment.provider.user.name,
        pet_id=appointment.pet_id,
        pet_name=appointment.pet_name,
        start=as_utc(appointment.start_at),
        end=as_utc(appointment.end_at),
        join_opens_at=opens,
        join_closes_at=closes,
        can_join=can_join,
        reason=reason,
        consultation_notes=appointment.consultation_notes,
    )


def join_check(appointment: Appointment, user: User) -> tuple[bool, str | None]:
    """Whether this user may join the call right now, and why not."""
    if user.id not in {appointment.owner_id, appointment.provider.user_id}:
        return False, "Only the booked pet owner and veterinarian can join this consultation"
    if appointment.package.service_type != ServiceType.ONLINE:
        return False, "This appointment is not an online consultation"
    if appointment.status != AppointmentStatus.BOOKED:
        return False, f"This appointment is {appointment.status.value.lower()}"
    opens, closes = _window(appointment)
    now = utc_now()
    if now < opens:
        return False, f"The room opens at {to_local(opens).strftime('%I:%M %p, %d %b')}"
    if now > closes:
        return False, "This consultation's time has passed"
    return True, None


def can_join_by_id(db: Session, appointment_id: int, user: User) -> tuple[bool, str | None]:
    appointment = appointment_repository.find_by_id(db, appointment_id)
    if appointment is None:
        return False, "Appointment not found"
    return join_check(appointment, user)


def save_notes(
    db: Session, appointment_id: int, data: ConsultationNotesRequest, user: User
) -> ConsultationRoomResponse:
    """The vet records notes; they're copied to the pet's health record (F10)."""
    appointment = appointment_service.require_participant(db, appointment_id, user)
    if appointment.provider.user_id != user.id:
        raise ForbiddenError("Only the veterinarian can write consultation notes")
    if appointment.status == AppointmentStatus.CANCELLED:
        raise BadRequestError("This appointment was cancelled")
    if as_utc(appointment.start_at) > utc_now():
        raise BadRequestError("Notes can be written once the consultation has started")

    appointment.consultation_notes = data.notes.strip()
    appointment.status = AppointmentStatus.COMPLETED
    appointment_repository.save(db, appointment)

    if appointment.pet_id is not None:
        record = health_record_repository.find_by_appointment(db, appointment.id) or HealthRecord(
            pet_id=appointment.pet_id, appointment_id=appointment.id, created_by_id=user.id
        )
        record.record_type = RecordType.VISIT
        record.title = f"{appointment.package.name} with Dr. {appointment.provider.user.name}"
        record.details = appointment.consultation_notes
        record.record_date = to_local(appointment.start_at).date() if appointment.start_at else date.today()
        record.vet_name = appointment.provider.user.name
        health_record_repository.save(db, record)

    notification_service.notify(
        db,
        appointment.owner_id,
        "Consultation notes added",
        f"Dr. {appointment.provider.user.name} added notes for {appointment.pet_name}.",
        f"/pets/{appointment.pet_id}" if appointment.pet_id else "/appointments",
    )
    return room(db, appointment_id, user)


def _window(appointment: Appointment):
    opens = as_utc(appointment.start_at) - timedelta(minutes=settings.consultation_join_early_minutes)
    closes = as_utc(appointment.end_at) + timedelta(minutes=settings.consultation_join_late_minutes)
    return opens, closes
