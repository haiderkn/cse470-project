from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, Enum, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.core.timeutils import utc_now
from app.models.role import Role
from app.models.verification_status import VerificationStatus

if TYPE_CHECKING:
    from app.models.clinic import Clinic
    from app.models.service_package import ServicePackage
    from app.models.user import User


class ProviderProfile(Base):
    """Profile of a veterinarian or groomer who can be booked (F1, F4)."""

    __tablename__ = "provider_profiles"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), unique=True, index=True
    )
    provider_type: Mapped[Role] = mapped_column(Enum(Role, native_enum=False, length=20))
    clinic_id: Mapped[int | None] = mapped_column(
        ForeignKey("clinics.id", ondelete="SET NULL"), default=None, index=True
    )
    specialization: Mapped[str | None] = mapped_column(String(150), default=None)
    area: Mapped[str] = mapped_column(String(100), index=True)
    phone: Mapped[str | None] = mapped_column(String(30), default=None)
    bio: Mapped[str | None] = mapped_column(Text, default=None)
    verification_status: Mapped[VerificationStatus] = mapped_column(
        Enum(VerificationStatus, native_enum=False, length=20), default=VerificationStatus.PENDING
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)

    user: Mapped["User"] = relationship(lazy="joined")
    clinic: Mapped["Clinic | None"] = relationship(lazy="joined")
    packages: Mapped[list["ServicePackage"]] = relationship(
        back_populates="provider", cascade="all, delete-orphan", order_by="ServicePackage.price"
    )
