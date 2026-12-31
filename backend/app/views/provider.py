from datetime import datetime

from pydantic import Field, field_validator

from app.models.role import Role
from app.models.service_package import ServiceType
from app.models.verification_status import VerificationStatus
from app.views.auth import CamelModel

_TIME_PATTERN = r"^([01]\d|2[0-3]):[0-5]\d$"


class ProviderProfileRequest(CamelModel):
    """Create or update the logged-in vet's / groomer's profile."""

    clinic_id: int | None = None
    specialization: str | None = Field(default=None, max_length=150)
    area: str = Field(min_length=2, max_length=100)
    phone: str | None = Field(default=None, max_length=30)
    bio: str | None = Field(default=None, max_length=4000)


class ServicePackageRequest(CamelModel):
    name: str = Field(min_length=2, max_length=150)
    service_type: ServiceType
    duration_minutes: int = Field(ge=10, le=480)
    price: float = Field(ge=0, le=1_000_000)
    description: str | None = Field(default=None, max_length=500)


class ServicePackageResponse(CamelModel):
    id: int
    name: str
    service_type: ServiceType
    duration_minutes: int
    price: float
    description: str | None


class AvailabilityRuleView(CamelModel):
    day_of_week: int = Field(ge=0, le=6, description="0 = Sunday ... 6 = Saturday")
    start_time: str = Field(pattern=_TIME_PATTERN, examples=["09:00"])
    end_time: str = Field(pattern=_TIME_PATTERN, examples=["17:00"])

    @field_validator("end_time")
    @classmethod
    def end_after_start(cls, v: str, info) -> str:
        start = info.data.get("start_time")
        if start and v <= start:
            raise ValueError("End time must be after start time")
        return v


class ProviderSummaryResponse(CamelModel):
    """One row in the search results / compare table."""

    id: int
    user_id: int
    name: str
    type: Role
    clinic_id: int | None
    clinic_name: str | None
    area: str
    specialization: str | None
    verified: bool
    verification_status: VerificationStatus
    rating: float | None
    review_count: int
    min_price: float | None
    services: list[ServiceType]


class ProviderDetailResponse(ProviderSummaryResponse):
    phone: str | None
    bio: str | None
    email: str
    packages: list[ServicePackageResponse]
    created_at: datetime


class SlotResponse(CamelModel):
    start: datetime
    end: datetime
    available: bool
