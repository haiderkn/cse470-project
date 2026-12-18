import enum
from datetime import datetime

from sqlalchemy import Boolean, DateTime, Enum, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.core.timeutils import utc_now


class CareTaskType(str, enum.Enum):
    VACCINATION = "VACCINATION"
    MEDICATION = "MEDICATION"
    GROOMING = "GROOMING"
    CHECKUP = "CHECKUP"
    OTHER = "OTHER"


class Repeat(str, enum.Enum):
    NONE = "NONE"
    DAILY = "DAILY"
    WEEKLY = "WEEKLY"
    MONTHLY = "MONTHLY"
    YEARLY = "YEARLY"


class CareTask(Base):
    """A care-plan item with reminders (F8). Repeating tasks move their due date forward."""

    __tablename__ = "care_tasks"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    pet_id: Mapped[int] = mapped_column(ForeignKey("pets.id", ondelete="CASCADE"), index=True)
    owner_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    task_type: Mapped[CareTaskType] = mapped_column(Enum(CareTaskType, native_enum=False, length=20))
    title: Mapped[str] = mapped_column(String(200))
    notes: Mapped[str | None] = mapped_column(String(1000), default=None)
    due_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    repeat: Mapped[Repeat] = mapped_column(Enum(Repeat, native_enum=False, length=10), default=Repeat.NONE)
    repeat_until: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), default=None)
    remind_in_app: Mapped[bool] = mapped_column(Boolean, default=True)
    remind_email: Mapped[bool] = mapped_column(Boolean, default=False)
    # The due_at the last reminder was sent for, so each occurrence is reminded once.
    reminded_for: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), default=None)
    last_completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), default=None)
    active: Mapped[bool] = mapped_column(Boolean, default=True)
    prescription_id: Mapped[int | None] = mapped_column(
        ForeignKey("prescriptions.id", ondelete="CASCADE"), default=None
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
