"""Business logic for in-app notifications. Every module notifies users here."""
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.exceptions import ResourceNotFoundError
from app.core.mailer import send_email
from app.models.notification import Notification
from app.models.user import User
from app.repositories import notification_repository, user_repository


def notify(
    db: Session,
    user_id: int,
    title: str,
    body: str,
    link: str | None = None,
    email: bool = False,
    commit: bool = True,
) -> Notification:
    """Create a notification; optionally also email it.

    Pass commit=False to save it in the same transaction as the caller's change.
    """
    notification = Notification(user_id=user_id, title=title, body=body, link=link)
    notification_repository.add(db, notification)
    if commit:
        db.commit()
    if email:
        user = user_repository.find_by_id(db, user_id)
        if user is not None:
            url = f"{settings.frontend_url}{link}" if link else settings.frontend_url
            send_email(user.email, f"PetCare BD: {title}", f"{body}\n\nOpen: {url}")
    return notification


def list_for_user(db: Session, user: User) -> list[Notification]:
    return notification_repository.find_for_user(db, user.id)


def unread_count(db: Session, user: User) -> int:
    return notification_repository.count_unread(db, user.id)


def mark_read(db: Session, notification_id: int, user: User) -> Notification:
    notification = notification_repository.find_by_id_and_user(db, notification_id, user.id)
    if notification is None:
        raise ResourceNotFoundError("Notification", notification_id)
    notification.is_read = True
    return notification_repository.save(db, notification)


def mark_all_read(db: Session, user: User) -> None:
    notification_repository.mark_all_read(db, user.id)
