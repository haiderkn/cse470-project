from datetime import datetime

from pydantic import Field

from app.models.product import ProductCategory
from app.views.auth import CamelModel


class ProductRequest(CamelModel):
    name: str = Field(min_length=2, max_length=200)
    category: ProductCategory
    description: str | None = Field(default=None, max_length=4000)
    price: float = Field(gt=0, le=1_000_000)
    stock_quantity: int = Field(ge=0, le=100_000)
    active: bool = True


class ProductResponse(CamelModel):
    id: int
    shop_id: int
    shop_name: str
    name: str
    category: ProductCategory
    description: str | None
    price: float
    stock_quantity: int
    in_stock: bool
    image_url: str | None
    active: bool
    created_at: datetime
