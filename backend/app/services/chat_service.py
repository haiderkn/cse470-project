"""Business logic for owner-vet chat with photo/video sharing (F3).

A thread belongs to one pet, so the conversation is part of that pet's medical
history (shown on the pet's page). Only an owner who has booked the vet can chat.
"""
from fastapi import UploadFile
from sqlalchemy.orm import Session

from app.core.exceptions import BadRequestError, ForbiddenError, ResourceNotFoundError
from app.core.storage import IMAGE_TYPES, save_upload
from app.core.timeutils import utc_now
from app.models.appointment import AppointmentStatus
from app.models.chat_message import ChatMessage
from app.models.chat_thread import ChatThread
from app.models.user import User
from app.repositories import appointment_repository, chat_repository, pet_repository, provider_repository
from app.services import notification_service
from app.views.chat import ChatMessageResponse, ChatThreadResponse, OpenThreadRequest


def open_thread(db: Session, data: OpenThreadRequest, user: User) -> ChatThreadResponse:
    pet = pet_repository.find_by_id(db, data.pet_id)
    if pet is None or pet.owner_id != user.id:
        raise ResourceNotFoundError("Pet", data.pet_id)
    provider = provider_repository.find_by_id(db, data.provider_id)
    if provider is None:
        raise ResourceNotFoundError("Provider", data.provider_id)
    assigned = appointment_repository.owner_has_appointment_with(
        db, user.id, provider.id, {AppointmentStatus.BOOKED, AppointmentStatus.COMPLETED}
    )
    if not assigned:
        raise ForbiddenError("You can only chat with a vet you have an appointment with")

    thread = chat_repository.find_thread_by_parties(db, user.id, provider.id, pet.id)
    if thread is None:
        thread = chat_repository.save_thread(
            db, ChatThread(owner_id=user.id, provider_id=provider.id, pet_id=pet.id)
        )
    return _thread_response(db, thread)


def list_threads(db: Session, user: User, pet_id: int | None) -> list[ChatThreadResponse]:
    profile = provider_repository.find_by_user(db, user.id)
    threads = chat_repository.find_threads_for(db, user.id, profile.id if profile else None, pet_id)
    return [_thread_response(db, t) for t in threads]


def messages(db: Session, thread_id: int, user: User, after_id: int | None) -> list[ChatMessage]:
    require_participant(db, thread_id, user)
    return chat_repository.find_messages(db, thread_id, after_id)


def send_text(db: Session, thread_id: int, body: str, user: User) -> ChatMessageResponse:
    thread = require_participant(db, thread_id, user)
    text = body.strip()
    if not text:
        raise BadRequestError("Message is empty")
    message = ChatMessage(thread_id=thread.id, sender_id=user.id, body=text, created_at=utc_now())
    return _store(db, thread, message, user, text[:120])


def send_media(db: Session, thread_id: int, file: UploadFile, caption: str | None, user: User) -> ChatMessageResponse:
    thread = require_participant(db, thread_id, user)
    url = save_upload(file, "chat", allow_video=True)
    kind = "image" if (file.content_type or "").lower() in IMAGE_TYPES else "video"
    message = ChatMessage(
        thread_id=thread.id,
        sender_id=user.id,
        body=(caption or "").strip() or None,
        media_url=url,
        media_type=kind,
        created_at=utc_now(),
    )
    return _store(db, thread, message, user, f"Sent a {kind}")


def require_participant(db: Session, thread_id: int, user: User) -> ChatThread:
    thread = chat_repository.find_thread(db, thread_id)
    if thread is None or user.id not in {thread.owner_id, thread.provider.user_id}:
        raise ResourceNotFoundError("Chat", thread_id)
    return thread


def _store(db: Session, thread: ChatThread, message: ChatMessage, user: User, preview: str) -> ChatMessageResponse:
    chat_repository.save_message(db, thread, message)
    recipient = thread.provider.user_id if user.id == thread.owner_id else thread.owner_id
    notification_service.notify(db, recipient, f"New message from {user.name}", preview, f"/chats/{thread.id}")
    return ChatMessageResponse.model_validate(message)


def _thread_response(db: Session, thread: ChatThread) -> ChatThreadResponse:
    pet = pet_repository.find_by_id(db, thread.pet_id)
    last = chat_repository.last_message(db, thread.id)
    if last is None:
        preview = None
    elif last.media_type:
        preview = f"[{last.media_type}] {last.body or ''}".strip()
    else:
        preview = last.body
    return ChatThreadResponse(
        id=thread.id,
        owner_id=thread.owner_id,
        owner_name=thread.owner.name,
        provider_id=thread.provider_id,
        provider_user_id=thread.provider.user_id,
        provider_name=thread.provider.user.name,
        pet_id=thread.pet_id,
        pet_name=pet.name if pet else "Pet",
        last_message=preview,
        last_message_at=thread.last_message_at,
    )
