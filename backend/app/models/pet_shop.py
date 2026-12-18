from datetime import datetime

from sqlalchemy import DateTime, Enum, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.core.timeutils import utc_now
from app.models.verification_status import VerificationStatus


class PetShop(Base):
    """A pet shop registered by a SHOP_OWNER; must be verified to sell (F19)."""

    __tablename__ = "pet_shops"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    owner_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(200))
    trade_license_no: Mapped[str] = mapped_column(String(100))
    address: Mapped[str] = mapped_column(String(300))
    area: Mapped[str] = mapped_column(String(100))
    phone: Mapped[str] = mapped_column(String(30))
    description: Mapped[str | None] = mapped_column(Text, default=None)
    verification_status: Mapped[VerificationStatus] = mapped_column(
        Enum(VerificationStatus, native_enum=False, length=20), default=VerificationStatus.PENDING
    )
    review_note: Mapped[str | None] = mapped_column(String(500), default=None)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
