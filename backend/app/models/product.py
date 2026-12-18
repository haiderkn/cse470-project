import enum
from datetime import datetime
from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import Boolean, DateTime, Enum, ForeignKey, Integer, Numeric, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.core.timeutils import utc_now

if TYPE_CHECKING:
    from app.models.pet_shop import PetShop


class ProductCategory(str, enum.Enum):
    FOOD = "FOOD"
    LITTER = "LITTER"
    TOY = "TOY"
    ACCESSORY = "ACCESSORY"
    HEALTH = "HEALTH"
    OTHER = "OTHER"


class Product(Base):
    """A product in a shop's catalogue with its stock level (F20)."""

    __tablename__ = "products"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    shop_id: Mapped[int] = mapped_column(ForeignKey("pet_shops.id", ondelete="CASCADE"), index=True)
    name: Mapped[str] = mapped_column(String(200), index=True)
    category: Mapped[ProductCategory] = mapped_column(Enum(ProductCategory, native_enum=False, length=20), index=True)
    description: Mapped[str | None] = mapped_column(Text, default=None)
    price: Mapped[Decimal] = mapped_column(Numeric(10, 2))
    # Units available to buy. Checkout subtracts (reserves) stock immediately.
    stock_quantity: Mapped[int] = mapped_column(Integer, default=0)
    image_url: Mapped[str | None] = mapped_column(String(300), default=None)
    active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, onupdate=utc_now)

    shop: Mapped["PetShop"] = relationship(lazy="joined")
