from fastapi import APIRouter, status

from app.controllers import chat_controller
from app.routes import paths
from app.views.chat import ChatMessageResponse, ChatThreadResponse

# The WebSocket authenticates with ?token=, so the bearer dependency is set per route.
router = APIRouter(prefix=paths.CHATS, tags=["Chat & media (F3)"])

router.add_api_route(
    "", chat_controller.list_threads, methods=["GET"],
    response_model=list[ChatThreadResponse], summary="My chats (filter with ?petId=)",
)
router.add_api_route(
    "", chat_controller.open_thread, methods=["POST"],
    response_model=ChatThreadResponse, status_code=status.HTTP_201_CREATED,
    summary="Start or reopen a chat with your vet about a pet",
)
router.add_api_route(
    paths.CHAT_MESSAGES, chat_controller.list_messages, methods=["GET"],
    response_model=list[ChatMessageResponse], summary="Messages (use ?afterId= for new ones)",
)
router.add_api_route(
    paths.CHAT_MESSAGES, chat_controller.send_message, methods=["POST"],
    response_model=ChatMessageResponse, status_code=status.HTTP_201_CREATED,
    summary="Send a text message",
)
router.add_api_route(
    paths.CHAT_MEDIA, chat_controller.send_media, methods=["POST"],
    response_model=ChatMessageResponse, status_code=status.HTTP_201_CREATED,
    summary="Share a photo or video",
)
router.add_api_websocket_route(paths.CHAT_SOCKET, chat_controller.live_updates)
