from datetime import datetime

from pydantic import Field

from app.models.order import OrderStatus, PaymentMethod
from app.models.payment import PaymentStatus
from app.views.auth import CamelModel


class OrderItemResponse(CamelModel):
    product_id: int | None
    product_name: str
    unit_price: float
    quantity: int
    line_total: float


class StatusStep(CamelModel):
    status: OrderStatus
    at: datetime


class OrderResponse(CamelModel):
    id: int
    checkout_ref: str
    shop_id: int
    shop_name: str
    customer_id: int
    customer_name: str
    status: OrderStatus
    payment_method: PaymentMethod
    is_paid: bool
    subtotal: float
    delivery_fee: float
    total: float
    delivery_address: str
    phone: str
    reserved_until: datetime | None
    items: list[OrderItemResponse]
    history: list[StatusStep]
    can_cancel: bool
    created_at: datetime


class OrderStatusRequest(CamelModel):
    status: OrderStatus


class PaymentResponse(CamelModel):
    checkout_ref: str
    method: PaymentMethod
    amount: float
    status: PaymentStatus
    transaction_id: str | None
    payer_reference: str | None
    failure_reason: str | None
    expires_at: datetime | None
    paid_at: datetime | None


class PayRequest(CamelModel):
    """Sandbox payment details. Nothing here is stored except masked digits."""

    # bKash sandbox
    wallet_number: str | None = Field(default=None, pattern=r"^01\d{9}$", description="11-digit bKash number")
    pin: str | None = Field(default=None, pattern=r"^\d{5}$", description="5-digit PIN; 00000 = insufficient balance")
    # Card sandbox
    card_number: str | None = Field(default=None, description="4242 4242 4242 4242 succeeds; 4000 0000 0000 0002 is declined")
    expiry: str | None = Field(default=None, pattern=r"^(0[1-9]|1[0-2])/\d{2}$", description="MM/YY")
    cvc: str | None = Field(default=None, pattern=r"^\d{3,4}$")
    card_holder: str | None = Field(default=None, max_length=100)
