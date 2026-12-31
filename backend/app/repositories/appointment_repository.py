from datetime import datetime

from sqlalchemy import exists, select
from sqlalchemy.orm import Session

from app.models.appointment import Appointment, AppointmentStatus


def find_by_id(db: Session, appointment_id: int) -> Appointment | None:
    return db.get(Appointment, appointment_id)


def find_by_owner(db: Session, owner_id: int) -> list[Appointment]:
    stmt = select(Appointment).where(Appointment.owner_id == owner_id).order_by(Appointment.start_at)
    return list(db.scalars(stmt))


def find_by_provider(db: Session, provider_id: int) -> list[Appointment]:
    stmt = (
        select(Appointment)
        .where(Appointment.provider_id == provider_id)
        .order_by(Appointment.start_at)
    )
    return list(db.scalars(stmt))


def find_booked_between(
    db: Session, provider_id: int, start: datetime, end: datetime
) -> list[Appointment]:
    """Booked appointments of a provider that overlap [start, end)."""
    stmt = select(Appointment).where(
        Appointment.provider_id == provider_id,
        Appointment.status == AppointmentStatus.BOOKED,
        Appointment.start_at < end,
        Appointment.end_at > start,
    )
    return list(db.scalars(stmt))


def has_overlap(
    db: Session, provider_id: int, start: datetime, end: datetime, exclude_id: int | None = None
) -> bool:
    stmt = select(Appointment.id).where(
        Appointment.provider_id == provider_id,
        Appointment.status == AppointmentStatus.BOOKED,
        Appointment.start_at < end,
        Appointment.end_at > start,
    )
    if exclude_id is not None:
        stmt = stmt.where(Appointment.id != exclude_id)
    return db.scalar(select(exists(stmt))) or False


def owner_has_appointment_with(
    db: Session, owner_id: int, provider_id: int, statuses: set[AppointmentStatus]
) -> bool:
    stmt = select(Appointment.id).where(
        Appointment.owner_id == owner_id,
        Appointment.provider_id == provider_id,
        Appointment.status.in_(statuses),
    )
    return db.scalar(select(exists(stmt))) or False


def provider_has_seen_pet(db: Session, provider_id: int, pet_id: int) -> bool:
    """True if this provider has any booked or completed appointment for the pet."""
    stmt = select(Appointment.id).where(
        Appointment.provider_id == provider_id,
        Appointment.pet_id == pet_id,
        Appointment.status.in_({AppointmentStatus.BOOKED, AppointmentStatus.COMPLETED}),
    )
    return db.scalar(select(exists(stmt))) or False


def save(db: Session, appointment: Appointment) -> Appointment:
    db.add(appointment)
    db.commit()
    db.refresh(appointment)
    return appointment
