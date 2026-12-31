from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.models.chat_message import ChatMessage
from app.models.chat_thread import ChatThread


def find_thread(db: Session, thread_id: int) -> ChatThread | None:
    return db.get(ChatThread, thread_id)


def find_thread_by_parties(
    db: Session, owner_id: int, provider_id: int, pet_id: int
) -> ChatThread | None:
    return db.scalar(
        select(ChatThread).where(
            ChatThread.owner_id == owner_id,
            ChatThread.provider_id == provider_id,
            ChatThread.pet_id == pet_id,
        )
    )


def find_threads_for(
    db: Session, user_id: int, provider_id: int | None, pet_id: int | None = None
) -> list[ChatThread]:
    """Threads where the user is the owner, or the provider (if they have a profile)."""
    conditions = [ChatThread.owner_id == user_id]
    if provider_id is not None:
        conditions.append(ChatThread.provider_id == provider_id)
    stmt = select(ChatThread).where(or_(*conditions))
    if pet_id is not None:
        stmt = stmt.where(ChatThread.pet_id == pet_id)
    return list(db.scalars(stmt.order_by(ChatThread.last_message_at.desc())))


def find_messages(db: Session, thread_id: int, after_id: int | None = None, limit: int = 200) -> list[ChatMessage]:
    stmt = select(ChatMessage).where(ChatMessage.thread_id == thread_id)
    if after_id is not None:
        stmt = stmt.where(ChatMessage.id > after_id)
    stmt = stmt.order_by(ChatMessage.id.desc()).limit(limit)
    return list(reversed(list(db.scalars(stmt))))


def last_message(db: Session, thread_id: int) -> ChatMessage | None:
    stmt = (
        select(ChatMessage)
        .where(ChatMessage.thread_id == thread_id)
        .order_by(ChatMessage.id.desc())
        .limit(1)
    )
    return db.scalar(stmt)


def save_thread(db: Session, thread: ChatThread) -> ChatThread:
    db.add(thread)
    db.commit()
    db.refresh(thread)
    return thread


def save_message(db: Session, thread: ChatThread, message: ChatMessage) -> ChatMessage:
    thread.last_message_at = message.created_at
    db.add_all([thread, message])
    db.commit()
    db.refresh(message)
    return message
