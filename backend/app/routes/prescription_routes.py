from fastapi import APIRouter, Depends, status

from app.controllers import prescription_controller
from app.core.dependencies import bearer_scheme
from app.routes import paths
from app.views.prescription import PrescriptionResponse

router = APIRouter(
    prefix=paths.PRESCRIPTIONS, tags=["E-prescriptions (F7)"], dependencies=[Depends(bearer_scheme)]
)

router.add_api_route(
    "", prescription_controller.create_prescription, methods=["POST"],
    response_model=PrescriptionResponse, status_code=status.HTTP_201_CREATED,
    summary="Vet: write a prescription",
)
router.add_api_route(
    "", prescription_controller.list_prescriptions, methods=["GET"],
    response_model=list[PrescriptionResponse], summary="A pet's prescriptions (?petId=)",
)
router.add_api_route(
    paths.PRESCRIPTION_BY_ID, prescription_controller.get_prescription, methods=["GET"],
    response_model=PrescriptionResponse, summary="One prescription",
)
router.add_api_route(
    paths.PRESCRIPTION_PDF, prescription_controller.download_pdf, methods=["GET"],
    summary="Download as PDF",
)
