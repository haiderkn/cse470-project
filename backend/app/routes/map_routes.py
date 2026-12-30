from fastapi import APIRouter, Depends

from app.controllers import map_controller
from app.core.dependencies import bearer_scheme
from app.routes import paths
from app.views.map import MapClinicResponse

router = APIRouter(prefix=paths.MAP, tags=["Vet map & emergency (F11)"], dependencies=[Depends(bearer_scheme)])

router.add_api_route(
    paths.MAP_CLINICS, map_controller.nearby_clinics, methods=["GET"],
    response_model=list[MapClinicResponse], summary="Nearby clinics, open now, emergency mode",
)
