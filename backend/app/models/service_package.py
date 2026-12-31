import enum
from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import Boolean, Enum, ForeignKey, Integer, Numeric, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base

if TYPE_CHECKING:
    from app.models.provider_profile import ProviderProfile


class ServiceType(str, enum.Enum):
    CHECKUP = "CHECKUP"
    VACCINATION = "VACCINATION"
    BATHING = "BATHING"
    HAIRCUT = "HAIRCUT"
    HOME_VISIT = "HOME_VISIT"
    ONLINE = "ONLINE"  # video consultation (F2)


class ServicePackage(Base):
    """A bookable service offered by a provider, e.g. 'Full grooming, 60 min'."""

    __tablename__ = "service_packages"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    provider_id: Mapped[int] = mapped_column(
        ForeignKey("provider_profiles.id", ondelete="CASCADE"), index=True
    )
    name: Mapped[str] = mapped_column(String(150))
    service_type: Mapped[ServiceType] = mapped_column(Enum(ServiceType, native_enum=False, length=20))
    duration_minutes: Mapped[int] = mapped_column(Integer)
    price: Mapped[Decimal] = mapped_column(Numeric(10, 2))
    description: Mapped[str | None] = mapped_column(String(500), default=None)
    # Deleted packages are only deactivated so old appointments keep their details.
    active: Mapped[bool] = mapped_column(Boolean, default=True)

    provider: Mapped["ProviderProfile"] = relationship(back_populates="packages")
