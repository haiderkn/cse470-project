from datetime import datetime

from pydantic import Field

from app.models.support_ticket import TicketCategory, TicketStatus
from app.views.auth import CamelModel


class TicketRequest(CamelModel):
    category: TicketCategory
    reference: str | None = Field(default=None, max_length=100, examples=["Order #12"])
    subject: str = Field(min_length=4, max_length=200)
    description: str = Field(min_length=10, max_length=8000)


class TicketStatusRequest(CamelModel):
    status: TicketStatus
    admin_reply: str | None = Field(default=None, max_length=8000)


class TicketResponse(CamelModel):
    id: int
    user_id: int
    user_name: str
    user_email: str
    category: TicketCategory
    reference: str | None
    subject: str
    description: str
    status: TicketStatus
    admin_reply: str | None
    created_at: datetime
    updated_at: datetime
