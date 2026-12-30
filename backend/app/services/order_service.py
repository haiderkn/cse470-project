"""Order tracking and status changes (F17).

Placed -> Confirmed -> Shipped -> Delivered, set by the shop. The customer is
notified at every change. Cancelling puts the reserved stock back.
"""
import logging
from datetime import datetime

from sqlalchemy.orm import Session

from app.core.exceptions import BadRequestError, ForbiddenError, ResourceNotFoundError
from app.core.timeutils import as_utc, utc_now
from app.models.order import Order, OrderStatus, PaymentMethod
from app.models.payment import PaymentStatus
from app.models.role import Role
from app.models.user import User
from app.repositories import order_repository, payment_repository, product_repository
from app.services import notification_service, shop_service
from app.views.order import OrderItemResponse, OrderResponse, StatusStep

logger = logging.getLogger("app.orders")

NEXT_STATUS = {
    OrderStatus.PLACED: OrderStatus.CONFIRMED,
    OrderStatus.CONFIRMED: OrderStatus.SHIPPED,
    OrderStatus.SHIPPED: OrderStatus.DELIVERED,
}
CUSTOMER_CANCELLABLE = {OrderStatus.PENDING_PAYMENT, OrderStatus.PLACED, OrderStatus.CONFIRMED}
SHOP_CANCELLABLE = {OrderStatus.PLACED, OrderStatus.CONFIRMED}
STATUS_MESSAGES = {
    OrderStatus.PLACED: "has been placed",
    OrderStatus.CONFIRMED: "was confirmed by the shop",
    OrderStatus.SHIPPED: "is on its way",
    OrderStatus.DELIVERED: "was delivered",
    OrderStatus.CANCELLED: "was cancelled",
}


def find_mine(db: Session, user: User) -> list[OrderResponse]:
    return [to_response(o) for o in order_repository.find_by_customer(db, user.id)]


def find_for_my_shop(db: Session, user: User, status: OrderStatus | None) -> list[OrderResponse]:
    shop = shop_service.require_own(db, user)
    return [to_response(o) for o in order_repository.find_by_shop(db, shop.id, status)]


def find_one(db: Session, order_id: int, user: User) -> OrderResponse:
    order = _require(db, order_id)
    if user.id not in {order.customer_id, order.shop.owner_id} and user.role != Role.ADMIN:
        raise ResourceNotFoundError("Order", order_id)
    return to_response(order)


def update_status(db: Session, order_id: int, new_status: OrderStatus, user: User) -> OrderResponse:
    """Shop owner moves the order one step forward, or cancels before shipping."""
    order = _require(db, order_id)
    if order.shop.owner_id != user.id:
        raise ForbiddenError("This order belongs to another shop")
    if new_status == OrderStatus.CANCELLED:
        if order.status not in SHOP_CANCELLABLE:
            raise BadRequestError("Orders can only be cancelled before they are shipped")
        _cancel(db, order, "by the shop")
    else:
        if NEXT_STATUS.get(order.status) != new_status:
            expected = NEXT_STATUS.get(order.status)
            hint = f" Next step is {expected.value}." if expected else ""
            raise BadRequestError(f"Can't change {order.status.value} to {new_status.value}.{hint}")
        set_status(order, new_status)
        if new_status == OrderStatus.DELIVERED and order.payment_method == PaymentMethod.COD:
            order.is_paid = True  # cash collected on delivery
        db.add(order)
        db.commit()
        _notify_customer(db, order)
    db.refresh(order)
    return to_response(order)


def cancel_by_customer(db: Session, order_id: int, user: User) -> OrderResponse:
    order = _require(db, order_id)
    if order.customer_id != user.id:
        raise ResourceNotFoundError("Order", order_id)
    if order.status not in CUSTOMER_CANCELLABLE:
        raise BadRequestError("This order can no longer be cancelled")
    _cancel(db, order, "by you")
    db.refresh(order)
    return to_response(order)


def expire_unpaid_orders(db: Session) -> int:
    """Background job: cancel unpaid orders whose reservation ran out and free the stock."""
    expired = order_repository.find_expired_reservations(db, utc_now())
    refs = {o.checkout_ref for o in expired}
    for order in expired:
        restore_stock(db, order)
        set_status(order, OrderStatus.CANCELLED)
        order.reserved_until = None
        db.add(order)
        notification_service.notify(
            db, order.customer_id, "Order cancelled",
            f"Order #{order.id} was cancelled because payment wasn't completed in time.",
            "/orders", commit=False,
        )
    for ref in refs:
        payment = payment_repository.find_by_ref(db, ref)
        if payment and payment.status == PaymentStatus.PENDING:
            payment.status = PaymentStatus.EXPIRED
            db.add(payment)
    db.commit()
    if expired:
        logger.info("Released stock for %d unpaid order(s)", len(expired))
    return len(expired)


def set_status(order: Order, status: OrderStatus, at: datetime | None = None) -> None:
    order.status = status
    order.status_history = [*(order.status_history or []), {"status": status.value, "at": (at or utc_now()).isoformat()}]


def restore_stock(db: Session, order: Order) -> None:
    ids = [i.product_id for i in order.items if i.product_id is not None]
    products = product_repository.find_many_for_update(db, ids)
    for item in order.items:
        product = products.get(item.product_id)
        if product is not None:
            product.stock_quantity += item.quantity
            db.add(product)


def to_response(order: Order) -> OrderResponse:
    return OrderResponse(
        id=order.id,
        checkout_ref=order.checkout_ref,
        shop_id=order.shop_id,
        shop_name=order.shop.name,
        customer_id=order.customer_id,
        customer_name=order.customer.name,
        status=order.status,
        payment_method=order.payment_method,
        is_paid=order.is_paid,
        subtotal=float(order.subtotal),
        delivery_fee=float(order.delivery_fee),
        total=float(order.total),
        delivery_address=order.delivery_address,
        phone=order.phone,
        reserved_until=as_utc(order.reserved_until),
        items=[
            OrderItemResponse(
                product_id=i.product_id,
                product_name=i.product_name,
                unit_price=float(i.unit_price),
                quantity=i.quantity,
                line_total=float(i.unit_price * i.quantity),
            )
            for i in order.items
        ],
        history=[StatusStep(status=OrderStatus(h["status"]), at=datetime.fromisoformat(h["at"])) for h in order.status_history or []],
        can_cancel=order.status in CUSTOMER_CANCELLABLE,
        created_at=order.created_at,
    )


def _cancel(db: Session, order: Order, by: str) -> None:
    restore_stock(db, order)
    was_pending = order.status == OrderStatus.PENDING_PAYMENT
    set_status(order, OrderStatus.CANCELLED)
    order.reserved_until = None
    db.add(order)
    db.commit()
    if not was_pending:
        notification_service.notify(
            db, order.shop.owner_id, "Order cancelled", f"Order #{order.id} was cancelled {by}.", "/shop/dashboard"
        )
    _notify_customer(db, order)


def _notify_customer(db: Session, order: Order) -> None:
    notification_service.notify(
        db, order.customer_id, f"Order #{order.id} update",
        f"Your order from {order.shop.name} {STATUS_MESSAGES[order.status]}.",
        "/orders", email=order.status in {OrderStatus.SHIPPED, OrderStatus.DELIVERED, OrderStatus.CANCELLED},
    )


def _require(db: Session, order_id: int) -> Order:
    order = order_repository.find_by_id(db, order_id)
    if order is None:
        raise ResourceNotFoundError("Order", order_id)
    return order
