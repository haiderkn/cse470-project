import enum
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, Enum, Float, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.core.timeutils import utc_now

if TYPE_CHECKING:
    from app.models.user import User


class ReportType(str, enum.Enum):
    LOST = "LOST"
    FOUND = "FOUND"


class ReportStatus(str, enum.Enum):
    OPEN = "OPEN"
    RESOLVED = "RESOLVED"


class LostFoundReport(Base):
    """A lost or found pet with photo and map location (F12)."""

    __tablename__ = "lost_found_reports"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    reporter_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    report_type: Mapped[ReportType] = mapped_column(Enum(ReportType, native_enum=False, length=10))
    pet_name: Mapped[str | None] = mapped_column(String(100), default=None)
    species: Mapped[str] = mapped_column(String(50), index=True)
    breed: Mapped[str | None] = mapped_column(String(100), default=None)
    color: Mapped[str] = mapped_column(String(100))
    description: Mapped[str | None] = mapped_column(Text, default=None)
    photo_url: Mapped[str] = mapped_column(String(300))
    latitude: Mapped[float] = mapped_column(Float)
    longitude: Mapped[float] = mapped_column(Float)
    location_text: Mapped[str | None] = mapped_column(String(255), default=None)
    seen_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    contact_phone: Mapped[str | None] = mapped_column(String(30), default=None)
    status: Mapped[ReportStatus] = mapped_column(
        Enum(ReportStatus, native_enum=False, length=10), default=ReportStatus.OPEN
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)

    reporter: Mapped["User"] = relationship(lazy="joined")
