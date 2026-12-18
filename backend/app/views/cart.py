from pydantic import Field

from app.models.order import PaymentMethod
from app.views.auth import CamelModel
from app.views.order import OrderResponse, PaymentResponse


class AddToCartRequest(CamelModel):
    product_id: int
    quantity: int = Field(default=1, ge=1, le=100)


class UpdateCartItemRequest(CamelModel):
    quantity: int = Field(ge=1, le=100)


class CartItemResponse(CamelModel):
    id: int
    product_id: int
    product_name: str
    image_url: str | None
    unit_price: float
    quantity: int
    line_total: float
    stock_quantity: int
    available: bool


class CartShopGroup(CamelModel):
    """Items from one shop; each group becomes a separate order at checkout."""

    shop_id: int
    shop_name: str
    items: list[CartItemResponse]
    subtotal: float
    delivery_fee: float


class CartResponse(CamelModel):
    shops: list[CartShopGroup]
    item_count: int
    total: float


class CheckoutRequest(CamelModel):
    delivery_address: str = Field(min_length=5, max_length=300)
    phone: str = Field(min_length=5, max_length=30)
    payment_method: PaymentMethod


class CheckoutResponse(CamelModel):
    checkout_ref: str
    orders: list[OrderResponse]
    payment: PaymentResponse
