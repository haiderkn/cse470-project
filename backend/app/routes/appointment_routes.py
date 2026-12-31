from fastapi import APIRouter, Depends, status

from app.controllers import appointment_controller
from app.core.dependencies import bearer_scheme
from app.routes import paths
from app.views.appointment import AppointmentResponse

router = APIRouter(
    prefix=paths.APPOINTMENTS, tags=["Appointments (F1)"], dependencies=[Depends(bearer_scheme)]
)

router.add_api_route(
    "", appointment_controller.book, methods=["POST"],
    response_model=AppointmentResponse, status_code=status.HTTP_201_CREATED,
    summary="Book a slot (409 if just taken)",
)
router.add_api_route(
    paths.APPOINTMENTS_ME, appointment_controller.my_appointments, methods=["GET"],
    response_model=list[AppointmentResponse], summary="My appointments",
)
router.add_api_route(
    paths.APPOINTMENT_BY_ID, appointment_controller.get_appointment, methods=["GET"],
    response_model=AppointmentResponse, summary="One appointment",
)
router.add_api_route(
    paths.APPOINTMENT_RESCHEDULE, appointment_controller.reschedule, methods=["PATCH"],
    response_model=AppointmentResponse, summary="Move to another slot (not within 2 h)",
)
router.add_api_route(
    paths.APPOINTMENT_CANCEL, appointment_controller.cancel, methods=["POST"],
    response_model=AppointmentResponse, summary="Cancel (not within 2 h)",
)
router.add_api_route(
    paths.APPOINTMENT_COMPLETE, appointment_controller.complete, methods=["POST"],
    response_model=AppointmentResponse, summary="Provider: mark as completed",
)
