from datetime import date, datetime

from pydantic import Field

from app.models.health_record import RecordType
from app.views.auth import CamelModel


class HealthRecordRequest(CamelModel):
    pet_id: int
    record_type: RecordType
    title: str = Field(min_length=2, max_length=200)
    details: str | None = Field(default=None, max_length=8000)
    record_date: date
    vet_name: str | None = Field(default=None, max_length=150)


class HealthRecordResponse(CamelModel):
    id: int
    pet_id: int
    record_type: RecordType
    title: str
    details: str | None
    record_date: date
    vet_name: str | None
    attachment_url: str | None
    appointment_id: int | None
    prescription_id: int | None
    created_by_id: int | None
    created_at: datetime
