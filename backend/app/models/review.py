import enum
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, Enum, ForeignKey, Integer, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.core.timeutils import utc_now

if TYPE_CHECKING:
    from app.models.user import User


class ReviewTarget(str, enum.Enum):
    PROVIDER = "PROVIDER"  # a vet or groomer (provider_profiles.id)
    SHOP = "SHOP"          # a pet shop (pet_shops.id)


class Review(Base):
    """A 1-5 star review, allowed only after a completed visit or delivered order (F5)."""

    __tablename__ = "reviews"
    __table_args__ = (
        UniqueConstraint("author_id", "target_type", "target_id", name="uq_review_author_target"),
    )

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    author_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    target_type: Mapped[ReviewTarget] = mapped_column(Enum(ReviewTarget, native_enum=False, length=20))
    target_id: Mapped[int] = mapped_column(Integer, index=True)
    rating: Mapped[int] = mapped_column(Integer)
    comment: Mapped[str | None] = mapped_column(String(2000), default=None)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)

    author: Mapped["User"] = relationship(lazy="joined")
