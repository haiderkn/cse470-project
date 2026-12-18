from datetime import datetime

from pydantic import Field

from app.models.role import Role
from app.views.auth import CamelModel


class ProfileRequest(CamelModel):
    """Owner profile (F9). The location powers nearby lost-pet alerts (F12)."""

    name: str = Field(min_length=1, max_length=255)
    phone: str | None = Field(default=None, max_length=30)
    address: str | None = Field(default=None, max_length=255)
    area: str | None = Field(default=None, max_length=100)
    latitude: float | None = Field(default=None, ge=-90, le=90)
    longitude: float | None = Field(default=None, ge=-180, le=180)


class ProfileResponse(CamelModel):
    id: int
    name: str
    email: str
    role: Role
    phone: str | None
    address: str | None
    area: str | None
    latitude: float | None
    longitude: float | None
    created_at: datetime
