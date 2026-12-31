from fastapi import APIRouter

from app.controllers import consultation_controller
from app.routes import paths
from app.views.consultation import ConsultationRoomResponse, IceServer

# The WebSocket authenticates with ?token=, so the bearer dependency is set per route.
router = APIRouter(prefix=paths.CONSULTATIONS, tags=["Video consultation (F2)"])

router.add_api_route(
    paths.CONSULTATION_ICE_SERVERS, consultation_controller.ice_servers, methods=["GET"],
    response_model=list[IceServer], summary="STUN/TURN servers",
)
router.add_api_route(
    paths.CONSULTATION_BY_APPOINTMENT, consultation_controller.get_room, methods=["GET"],
    response_model=ConsultationRoomResponse, summary="Call details and whether I can join",
)
router.add_api_route(
    paths.CONSULTATION_NOTES, consultation_controller.save_notes, methods=["PUT"],
    response_model=ConsultationRoomResponse, summary="Vet: save notes to the pet's health record",
)
router.add_api_websocket_route(paths.CONSULTATION_SOCKET, consultation_controller.signaling)
