from fastapi import Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.models.notification import Notification
from app.models.user import User
from app.services import notification_service
from app.views.notification import UnreadCountResponse


def list_notifications(
    db: Session = Depends(get_db), user: User = Depends(get_current_user)
) -> list[Notification]:
    """Latest 50 notifications, newest first."""
    return notification_service.list_for_user(db, user)


def unread_count(
    db: Session = Depends(get_db), user: User = Depends(get_current_user)
) -> UnreadCountResponse:
    return UnreadCountResponse(unread=notification_service.unread_count(db, user))


def mark_read(
    notification_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)
) -> Notification:
    return notification_service.mark_read(db, notification_id, user)


def mark_all_read(db: Session = Depends(get_db), user: User = Depends(get_current_user)) -> None:
    notification_service.mark_all_read(db, user)
