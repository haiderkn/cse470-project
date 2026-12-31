from datetime import datetime

from pydantic import Field, field_validator

from app.models.verification_status import VerificationStatus
from app.views.auth import CamelModel

_TIME_PATTERN = r"^([01]\d|2[0-3]):[0-5]\d$"


class OpeningHours(CamelModel):
    day_of_week: int = Field(ge=0, le=6, description="0 = Sunday ... 6 = Saturday")
    open: str = Field(pattern=_TIME_PATTERN, examples=["09:00"])
    close: str = Field(pattern=_TIME_PATTERN, examples=["21:00"])

    @field_validator("close")
    @classmethod
    def close_after_open(cls, v: str, info) -> str:
        opening = info.data.get("open")
        if opening and v <= opening:
            raise ValueError("Closing time must be after opening time")
        return v


class ClinicRequest(CamelModel):
    name: str = Field(min_length=2, max_length=200)
    address: str = Field(min_length=3, max_length=300)
    area: str = Field(min_length=2, max_length=100)
    phone: str | None = Field(default=None, max_length=30)
    latitude: float | None = Field(default=None, ge=-90, le=90)
    longitude: float | None = Field(default=None, ge=-180, le=180)
    opening_hours: list[OpeningHours] = Field(default_factory=list)
    is_24_hours: bool = False
    has_emergency: bool = False
    services: str | None = Field(default=None, max_length=500)
    description: str | None = Field(default=None, max_length=4000)


class ClinicResponse(CamelModel):
    id: int
    owner_id: int
    name: str
    address: str
    area: str
    phone: str | None
    latitude: float | None
    longitude: float | None
    opening_hours: list[OpeningHours]
    is_24_hours: bool
    has_emergency: bool
    services: str | None
    description: str | None
    verification_status: VerificationStatus
    open_now: bool = False
    created_at: datetime
