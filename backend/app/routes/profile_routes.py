from fastapi import APIRouter, Depends

from app.controllers import profile_controller
from app.core.dependencies import bearer_scheme
from app.routes import paths
from app.views.profile import ProfileResponse

router = APIRouter(prefix=paths.USERS, tags=["Owner profile (F9)"], dependencies=[Depends(bearer_scheme)])

router.add_api_route(
    paths.USERS_ME, profile_controller.get_my_profile, methods=["GET"],
    response_model=ProfileResponse, summary="My profile",
)
router.add_api_route(
    paths.USERS_ME, profile_controller.update_my_profile, methods=["PUT"],
    response_model=ProfileResponse, summary="Update my profile and location",
)
