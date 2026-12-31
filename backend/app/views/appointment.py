from datetime import datetime

from pydantic import Field

from app.models.appointment import AppointmentStatus
from app.models.role import Role
from app.models.service_package import ServiceType
from app.views.auth import CamelModel


class BookAppointmentRequest(CamelModel):
    provider_id: int
    package_id: int
    start: datetime = Field(description="Slot start from GET /api/providers/{id}/slots")
    pet_id: int | None = Field(default=None, description="One of your pets (recommended)")
    pet_name: str | None = Field(default=None, max_length=100)
    notes: str | None = Field(default=None, max_length=1000)


class RescheduleRequest(CamelModel):
    start: datetime


class AppointmentProvider(CamelModel):
    id: int
    name: str
    type: Role


class AppointmentPackage(CamelModel):
    id: int
    name: str
    service_type: ServiceType
    duration_minutes: int
    price: float


class AppointmentOwner(CamelModel):
    id: int
    name: str
    phone: str | None


class AppointmentResponse(CamelModel):
    id: int
    start: datetime
    end: datetime
    status: AppointmentStatus
    pet_id: int | None
    pet_name: str
    notes: str | None
    price: float
    is_online: bool
    can_change: bool
    consultation_notes: str | None
    provider: AppointmentProvider
    package: AppointmentPackage
    owner: AppointmentOwner
    created_at: datetime
