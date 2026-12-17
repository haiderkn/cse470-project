from datetime import datetime

from app.views.auth import CamelModel


class NotificationResponse(CamelModel):
    id: int
    title: str
    body: str
    link: str | None
    is_read: bool
    created_at: datetime


class UnreadCountResponse(CamelModel):
    unread: int
