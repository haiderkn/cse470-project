from fastapi import Depends, File, Form, Query, UploadFile, WebSocket, WebSocketDisconnect
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import get_current_user, user_from_token
from app.core.exceptions import AppError
from app.core.websocket_manager import rooms
from app.models.chat_message import ChatMessage
from app.models.user import User
from app.services import chat_service
from app.views.chat import ChatMessageResponse, ChatThreadResponse, OpenThreadRequest, SendMessageRequest

AUTH_FAILED = 4401
NOT_FOUND = 4404


def _room(thread_id: int) -> str:
    return f"chat:{thread_id}"


def list_threads(
    pet_id: int | None = Query(default=None, alias="petId"),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> list[ChatThreadResponse]:
    return chat_service.list_threads(db, user, pet_id)


def open_thread(
    data: OpenThreadRequest, db: Session = Depends(get_db), user: User = Depends(get_current_user)
) -> ChatThreadResponse:
    """Find or start the chat with your vet about one pet."""
    return chat_service.open_thread(db, data, user)


def list_messages(
    thread_id: int,
    after_id: int | None = Query(default=None, alias="afterId"),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> list[ChatMessage]:
    return chat_service.messages(db, thread_id, user, after_id)


def send_message(
    thread_id: int,
    data: SendMessageRequest,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> ChatMessageResponse:
    message = chat_service.send_text(db, thread_id, data.body, user)
    rooms.broadcast_from_thread(_room(thread_id), {"type": "message", "message": message.model_dump(mode="json", by_alias=True)})
    return message


def send_media(
    thread_id: int,
    file: UploadFile = File(...),
    caption: str | None = Form(default=None),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> ChatMessageResponse:
    """Share a photo or video (max UPLOAD_MAX_MB)."""
    message = chat_service.send_media(db, thread_id, file, caption, user)
    rooms.broadcast_from_thread(_room(thread_id), {"type": "message", "message": message.model_dump(mode="json", by_alias=True)})
    return message


async def live_updates(
    websocket: WebSocket,
    thread_id: int,
    token: str | None = Query(default=None),
    db: Session = Depends(get_db),
) -> None:
    """Pushes {"type": "message", "message": {...}} as soon as anyone posts.

    Connect with ws(s)://host/api/chats/{id}/ws?token=<jwt>. Sending happens
    through the REST endpoints, so messages are always saved first.
    """
    await websocket.accept()
    user = user_from_token(db, token)
    if user is None:
        await websocket.close(code=AUTH_FAILED)
        return
    try:
        chat_service.require_participant(db, thread_id, user)
    except AppError:
        await websocket.close(code=NOT_FOUND)
        return

    room = _room(thread_id)
    connection_key = id(websocket)  # one user may have several tabs open
    rooms.join(room, connection_key, websocket)
    try:
        while True:
            await websocket.receive_text()  # keep-alive pings from the client
    except (WebSocketDisconnect, RuntimeError):
        pass
    finally:
        rooms.leave(room, connection_key, websocket)
