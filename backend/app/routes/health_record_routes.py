from fastapi import APIRouter, Depends, status

from app.controllers import health_record_controller
from app.core.dependencies import bearer_scheme
from app.routes import paths
from app.views.health_record import HealthRecordResponse

router = APIRouter(
    prefix=paths.HEALTH_RECORDS, tags=["Health records (F10)"], dependencies=[Depends(bearer_scheme)]
)

router.add_api_route(
    "", health_record_controller.list_records, methods=["GET"],
    response_model=list[HealthRecordResponse], summary="A pet's medical history (?petId=)",
)
router.add_api_route(
    "", health_record_controller.create_record, methods=["POST"],
    response_model=HealthRecordResponse, status_code=status.HTTP_201_CREATED,
    summary="Add a visit, vaccination, allergy or treatment",
)
router.add_api_route(
    paths.HEALTH_RECORD_BY_ID, health_record_controller.delete_record, methods=["DELETE"],
    status_code=status.HTTP_204_NO_CONTENT, summary="Delete an entry",
)
