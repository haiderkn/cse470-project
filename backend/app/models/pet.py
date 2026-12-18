from datetime import date, datetime

from sqlalchemy import Date, DateTime, Float, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.core.timeutils import utc_now


class Pet(Base):
    """A pet profile (F9). Adoption (F13) moves a pet to a new owner."""

    __tablename__ = "pets"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    owner_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    name: Mapped[str] = mapped_column(String(100))
    species: Mapped[str] = mapped_column(String(50))
    breed: Mapped[str | None] = mapped_column(String(100), default=None)
    sex: Mapped[str | None] = mapped_column(String(10), default=None)  # MALE / FEMALE / UNKNOWN
    birth_date: Mapped[date | None] = mapped_column(Date, default=None)
    weight_kg: Mapped[float | None] = mapped_column(Float, default=None)
    color: Mapped[str | None] = mapped_column(String(100), default=None)
    photo_url: Mapped[str | None] = mapped_column(String(300), default=None)
    care_notes: Mapped[str | None] = mapped_column(Text, default=None)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, onupdate=utc_now
    )
