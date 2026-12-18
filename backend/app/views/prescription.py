from datetime import datetime

from pydantic import Field

from app.views.auth import CamelModel


class PrescriptionItemView(CamelModel):
    medication: str = Field(min_length=1, max_length=150)
    dosage: str = Field(min_length=1, max_length=100, examples=["5 ml", "1 tablet"])
    times_per_day: int = Field(ge=1, le=4)
    duration_days: int = Field(ge=1, le=365)
    notes: str | None = Field(default=None, max_length=300)


class PrescriptionRequest(CamelModel):
    pet_id: int
    appointment_id: int | None = None
    diagnosis: str = Field(min_length=2, max_length=500)
    instructions: str | None = Field(default=None, max_length=4000)
    items: list[PrescriptionItemView] = Field(min_length=1, max_length=20)
    create_reminders: bool = Field(default=True, description="Add medication reminders to the care plan")


class PrescriptionResponse(CamelModel):
    id: int
    pet_id: int
    pet_name: str
    vet_id: int
    vet_name: str
    appointment_id: int | None
    diagnosis: str
    instructions: str | None
    items: list[PrescriptionItemView]
    issued_at: datetime
