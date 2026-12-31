from fastapi import APIRouter, Depends, status

from app.controllers import clinic_controller
from app.core.dependencies import bearer_scheme
from app.routes import paths
from app.views.clinic import ClinicResponse

router = APIRouter(prefix=paths.CLINICS, tags=["Clinics (F4)"], dependencies=[Depends(bearer_scheme)])

router.add_api_route(
    "", clinic_controller.search_clinics, methods=["GET"],
    response_model=list[ClinicResponse], summary="Search verified clinics",
)
router.add_api_route(
    "", clinic_controller.create_clinic, methods=["POST"],
    response_model=ClinicResponse, status_code=status.HTTP_201_CREATED,
    summary="Register a clinic (vets/groomers; starts PENDING)",
)
router.add_api_route(
    paths.CLINICS_MINE, clinic_controller.my_clinics, methods=["GET"],
    response_model=list[ClinicResponse], summary="Clinics I registered",
)
router.add_api_route(
    paths.CLINICS_ADMIN, clinic_controller.all_clinics_admin, methods=["GET"],
    response_model=list[ClinicResponse], summary="Admin: all clinics",
)
router.add_api_route(
    paths.CLINIC_BY_ID, clinic_controller.get_clinic, methods=["GET"],
    response_model=ClinicResponse, summary="Clinic profile",
)
router.add_api_route(
    paths.CLINIC_BY_ID, clinic_controller.update_clinic, methods=["PUT"],
    response_model=ClinicResponse, summary="Edit my clinic",
)
router.add_api_route(
    paths.CLINIC_VERIFY, clinic_controller.verify_clinic, methods=["PUT"],
    response_model=ClinicResponse, summary="Admin: verify or reject a clinic",
)
