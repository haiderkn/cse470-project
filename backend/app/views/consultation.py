from datetime import datetime

from pydantic import Field

from app.views.auth import CamelModel


class IceServer(CamelModel):
    urls: str
    username: str | None = None
    credential: str | None = None


class ConsultationRoomResponse(CamelModel):
    """Who is in the call and whether it can be joined right now (F2)."""

    appointment_id: int
    my_role: str  # "OWNER" or "PROVIDER"
    owner_name: str
    provider_name: str
    pet_id: int | None
    pet_name: str
    start: datetime
    end: datetime
    join_opens_at: datetime
    join_closes_at: datetime
    can_join: bool
    reason: str | None
    consultation_notes: str | None


class ConsultationNotesRequest(CamelModel):
    notes: str = Field(min_length=3, max_length=8000)
