from fastapi import Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.models.user import User
from app.services import appointment_service
from app.views.appointment import AppointmentResponse, BookAppointmentRequest, RescheduleRequest


def book(
    data: BookAppointmentRequest, db: Session = Depends(get_db), user: User = Depends(get_current_user)
) -> AppointmentResponse:
    """409 if the slot was taken meanwhile."""
    return appointment_service.book(db, data, user)


def my_appointments(
    db: Session = Depends(get_db), user: User = Depends(get_current_user)
) -> list[AppointmentResponse]:
    return appointment_service.find_mine(db, user)


def get_appointment(
    appointment_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)
) -> AppointmentResponse:
    return appointment_service.find_one(db, appointment_id, user)


def reschedule(
    appointment_id: int,
    data: RescheduleRequest,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> AppointmentResponse:
    return appointment_service.reschedule(db, appointment_id, data, user)


def cancel(
    appointment_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)
) -> AppointmentResponse:
    return appointment_service.cancel(db, appointment_id, user)


def complete(
    appointment_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)
) -> AppointmentResponse:
    return appointment_service.complete(db, appointment_id, user)
