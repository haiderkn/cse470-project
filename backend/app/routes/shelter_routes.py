from fastapi import APIRouter, Depends

from app.controllers import shelter_controller
from app.core.dependencies import bearer_scheme
from app.routes import paths
from app.views.adoption import ShelterResponse

router = APIRouter(prefix=paths.SHELTERS, tags=["Shelters (F13)"], dependencies=[Depends(bearer_scheme)])

router.add_api_route(
    paths.SHELTERS_ME, shelter_controller.my_shelter, methods=["GET"],
    response_model=ShelterResponse, summary="My shelter profile",
)
router.add_api_route(
    paths.SHELTERS_ME, shelter_controller.save_my_shelter, methods=["PUT"],
    response_model=ShelterResponse, summary="Create or update my shelter profile",
)
router.add_api_route(
    paths.SHELTERS_ADMIN, shelter_controller.all_shelters_admin, methods=["GET"],
    response_model=list[ShelterResponse], summary="Admin: all shelters",
)
router.add_api_route(
    paths.SHELTER_VERIFY, shelter_controller.verify_shelter, methods=["PUT"],
    response_model=ShelterResponse, summary="Admin: verify or reject a shelter",
)
