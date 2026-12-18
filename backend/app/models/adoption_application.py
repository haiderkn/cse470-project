import enum
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, Enum, ForeignKey, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.core.timeutils import utc_now

if TYPE_CHECKING:
    from app.models.adoption_listing import AdoptionListing
    from app.models.user import User


class ApplicationStatus(str, enum.Enum):
    SUBMITTED = "SUBMITTED"
    MEETING_SCHEDULED = "MEETING_SCHEDULED"
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"


class AdoptionApplication(Base):
    """Someone's request to adopt a listed pet, reviewed by the shelter (F13)."""

    __tablename__ = "adoption_applications"
    __table_args__ = (UniqueConstraint("listing_id", "applicant_id", name="uq_application_listing_applicant"),)

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    listing_id: Mapped[int] = mapped_column(
        ForeignKey("adoption_listings.id", ondelete="CASCADE"), index=True
    )
    applicant_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    phone: Mapped[str] = mapped_column(String(30))
    housing_details: Mapped[str] = mapped_column(Text)
    experience: Mapped[str | None] = mapped_column(Text, default=None)
    other_pets: Mapped[str | None] = mapped_column(String(500), default=None)
    status: Mapped[ApplicationStatus] = mapped_column(
        Enum(ApplicationStatus, native_enum=False, length=20), default=ApplicationStatus.SUBMITTED
    )
    meeting_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), default=None)
    shelter_note: Mapped[str | None] = mapped_column(String(1000), default=None)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
    decided_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), default=None)

    listing: Mapped["AdoptionListing"] = relationship(lazy="joined")
    applicant: Mapped["User"] = relationship(lazy="joined")
