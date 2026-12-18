import enum
from datetime import date, datetime

from sqlalchemy import Date, DateTime, Enum, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.core.timeutils import utc_now


class RecordType(str, enum.Enum):
    VISIT = "VISIT"
    VACCINATION = "VACCINATION"
    ALLERGY = "ALLERGY"
    PRESCRIPTION = "PRESCRIPTION"
    TREATMENT = "TREATMENT"
    SCREENING = "SCREENING"
    NOTE = "NOTE"


class HealthRecord(Base):
    """One entry in a pet's medical history (F10)."""

    __tablename__ = "health_records"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    pet_id: Mapped[int] = mapped_column(ForeignKey("pets.id", ondelete="CASCADE"), index=True)
    record_type: Mapped[RecordType] = mapped_column(Enum(RecordType, native_enum=False, length=20))
    title: Mapped[str] = mapped_column(String(200))
    details: Mapped[str | None] = mapped_column(Text, default=None)
    record_date: Mapped[date] = mapped_column(Date)
    vet_name: Mapped[str | None] = mapped_column(String(150), default=None)
    attachment_url: Mapped[str | None] = mapped_column(String(300), default=None)
    created_by_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), default=None
    )
    # Set when the entry came from another feature, so it can be updated or linked.
    appointment_id: Mapped[int | None] = mapped_column(
        ForeignKey("appointments.id", ondelete="SET NULL"), default=None, index=True
    )
    prescription_id: Mapped[int | None] = mapped_column(
        ForeignKey("prescriptions.id", ondelete="CASCADE"), default=None, index=True
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
