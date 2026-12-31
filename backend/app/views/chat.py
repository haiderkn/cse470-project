from datetime import datetime

from pydantic import Field

from app.views.auth import CamelModel


class OpenThreadRequest(CamelModel):
    provider_id: int = Field(description="The vet you have an appointment with")
    pet_id: int


class ChatThreadResponse(CamelModel):
    id: int
    owner_id: int
    owner_name: str
    provider_id: int
    provider_user_id: int
    provider_name: str
    pet_id: int
    pet_name: str
    last_message: str | None
    last_message_at: datetime


class SendMessageRequest(CamelModel):
    body: str = Field(min_length=1, max_length=4000)


class ChatMessageResponse(CamelModel):
    id: int
    thread_id: int
    sender_id: int
    body: str | None
    media_url: str | None
    media_type: str | None
    created_at: datetime
