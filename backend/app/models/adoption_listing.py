import enum
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, Enum, ForeignKey, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.core.timeutils import utc_now

if TYPE_CHECKING:
    from app.models.pet import Pet
    from app.models.shelter import Shelter


class ListingStatus(str, enum.Enum):
    AVAILABLE = "AVAILABLE"
    ADOPTED = "ADOPTED"
    CLOSED = "CLOSED"


class AdoptionListing(Base):
    """A shelter pet available for adoption. The pet's profile is a normal Pet (F9)."""

    __tablename__ = "adoption_listings"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    shelter_id: Mapped[int] = mapped_column(ForeignKey("shelters.id", ondelete="CASCADE"), index=True)
    pet_id: Mapped[int] = mapped_column(ForeignKey("pets.id", ondelete="CASCADE"), unique=True)
    description: Mapped[str | None] = mapped_column(Text, default=None)
    status: Mapped[ListingStatus] = mapped_column(
        Enum(ListingStatus, native_enum=False, length=20), default=ListingStatus.AVAILABLE
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)

    shelter: Mapped["Shelter"] = relationship(lazy="joined")
    pet: Mapped["Pet"] = relationship(lazy="joined")
