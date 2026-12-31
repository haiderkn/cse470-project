from fastapi import Depends, Query, WebSocket, WebSocketDisconnect
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import get_current_user, user_from_token
from app.core.websocket_manager import rooms
from app.models.user import User
from app.services import consultation_service
from app.views.consultation import ConsultationNotesRequest, ConsultationRoomResponse, IceServer

POLICY_VIOLATION = 4403
AUTH_FAILED = 4401


def ice_servers(_: User = Depends(get_current_user)) -> list[IceServer]:
    """STUN/TURN servers for the browser's RTCPeerConnection."""
    return consultation_service.ice_servers()


def get_room(
    appointment_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)
) -> ConsultationRoomResponse:
    return consultation_service.room(db, appointment_id, user)


def save_notes(
    appointment_id: int,
    data: ConsultationNotesRequest,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> ConsultationRoomResponse:
    return consultation_service.save_notes(db, appointment_id, data, user)


async def signaling(
    websocket: WebSocket,
    appointment_id: int,
    token: str | None = Query(default=None),
    db: Session = Depends(get_db),
) -> None:
    """WebRTC signaling: relays offer / answer / ice-candidate between the two people.

    Connect with ws(s)://host/api/consultations/{id}/ws?token=<jwt>.
    """
    await websocket.accept()
    user = user_from_token(db, token)
    if user is None:
        await websocket.close(code=AUTH_FAILED)
        return
    allowed, reason = consultation_service.can_join_by_id(db, appointment_id, user)
    if not allowed:
        await websocket.send_json({"type": "not-allowed", "message": reason})
        await websocket.close(code=POLICY_VIOLATION)
        return

    room = f"consultation:{appointment_id}"
    previous = rooms.join(room, user.id, websocket)
    if previous is not None:  # same person opened a second tab: keep the newest
        await previous.close()
    # Whoever was already waiting creates the offer.
    await rooms.send_to_others(room, user.id, {"type": "peer-joined"})
    try:
        while True:
            message = await websocket.receive_json()
            await rooms.send_to_others(room, user.id, message)
    except (WebSocketDisconnect, RuntimeError, ValueError):
        pass
    finally:
        rooms.leave(room, user.id, websocket)
        await rooms.send_to_others(room, user.id, {"type": "peer-left"})
