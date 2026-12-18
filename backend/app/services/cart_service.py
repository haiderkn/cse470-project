"""Shopping cart and checkout (F16).

The cart can hold products from several shops. Checkout creates one order per
shop and reserves the stock right away. Cash-on-delivery orders are placed
immediately; bKash/card orders wait for payment for ORDER_RESERVATION_MINUTES,
after which the reservation is released.
"""
import uuid
from collections import defaultdict
from datetime import timedelta
from decimal import Decimal

from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.exceptions import BadRequestError, ResourceNotFoundError
from app.core.timeutils import utc_now
from app.models.cart_item import CartItem
from app.models.order import Order, OrderStatus, PaymentMethod
from app.models.order_item import OrderItem
from app.models.payment import Payment, PaymentStatus
from app.models.user import User
from app.models.verification_status import VerificationStatus
from app.repositories import cart_repository, payment_repository, product_repository
from app.services import notification_service, order_service, payment_service
from app.views.cart import (
    AddToCartRequest,
    CartItemResponse,
    CartResponse,
    CartShopGroup,
    CheckoutRequest,
    CheckoutResponse,
    UpdateCartItemRequest,
)

DELIVERY_FEE_PER_SHOP = Decimal("60.00")


def get_cart(db: Session, user: User) -> CartResponse:
    groups: dict[int, list[CartItem]] = defaultdict(list)
    for item in cart_repository.find_by_user(db, user.id):
        groups[item.product.shop_id].append(item)

    shops = []
    for items in groups.values():
        shop = items[0].product.shop
        responses = [_item_response(i) for i in items]
        subtotal = sum((r.line_total for r in responses if r.available), 0.0)
        shops.append(CartShopGroup(
            shop_id=shop.id, shop_name=shop.name, items=responses,
            subtotal=round(subtotal, 2), delivery_fee=float(DELIVERY_FEE_PER_SHOP),
        ))
    total = sum(s.subtotal + s.delivery_fee for s in shops)
    count = sum(i.quantity for s in shops for i in s.items)
    return CartResponse(shops=shops, item_count=count, total=round(total, 2))


def add(db: Session, data: AddToCartRequest, user: User) -> CartResponse:
    product = product_repository.find_by_id(db, data.product_id)
    if product is None or not product.active or product.shop.verification_status != VerificationStatus.VERIFIED:
        raise ResourceNotFoundError("Product", data.product_id)
    if product.shop.owner_id == user.id:
        raise BadRequestError("You can't buy from your own shop")
    item = cart_repository.find_by_product(db, user.id, product.id)
    quantity = data.quantity + (item.quantity if item else 0)
    if quantity > product.stock_quantity:
        raise BadRequestError(f"Only {product.stock_quantity} of '{product.name}' left in stock")
    if item is None:
        item = CartItem(user_id=user.id, product_id=product.id, quantity=quantity)
    item.quantity = quantity
    cart_repository.save(db, item)
    return get_cart(db, user)


def update_item(db: Session, item_id: int, data: UpdateCartItemRequest, user: User) -> CartResponse:
    item = _require_item(db, item_id, user)
    if data.quantity > item.product.stock_quantity:
        raise BadRequestError(f"Only {item.product.stock_quantity} of '{item.product.name}' left in stock")
    item.quantity = data.quantity
    cart_repository.save(db, item)
    return get_cart(db, user)


def remove_item(db: Session, item_id: int, user: User) -> CartResponse:
    cart_repository.delete_item(db, _require_item(db, item_id, user))
    return get_cart(db, user)


def checkout(db: Session, data: CheckoutRequest, user: User) -> CheckoutResponse:
    items = cart_repository.find_by_user(db, user.id)
    if not items:
        raise BadRequestError("Your cart is empty")

    # Lock the products, then check every line before changing anything.
    products = product_repository.find_many_for_update(db, [i.product_id for i in items])
    by_shop: dict[int, list[tuple[CartItem, object]]] = defaultdict(list)
    for item in items:
        product = products.get(item.product_id)
        if product is None or not product.active or product.shop.verification_status != VerificationStatus.VERIFIED:
            db.rollback()
            raise BadRequestError(f"'{item.product.name}' is no longer available. Remove it from your cart.")
        if item.quantity > product.stock_quantity:
            db.rollback()
            raise BadRequestError(
                f"Only {product.stock_quantity} of '{product.name}' left. Please update your cart."
            )
        by_shop[product.shop_id].append((item, product))

    now = utc_now()
    ref = uuid.uuid4().hex[:12].upper()
    is_cod = data.payment_method == PaymentMethod.COD
    reserved_until = None if is_cod else now + timedelta(minutes=settings.order_reservation_minutes)
    status = OrderStatus.PLACED if is_cod else OrderStatus.PENDING_PAYMENT

    orders = []
    grand_total = Decimal("0")
    for shop_id, lines in by_shop.items():
        subtotal = sum((p.price * i.quantity for i, p in lines), Decimal("0"))
        order = Order(
            checkout_ref=ref,
            customer_id=user.id,
            shop_id=shop_id,
            payment_method=data.payment_method,
            subtotal=subtotal,
            delivery_fee=DELIVERY_FEE_PER_SHOP,
            total=subtotal + DELIVERY_FEE_PER_SHOP,
            delivery_address=data.delivery_address.strip(),
            phone=data.phone.strip(),
            reserved_until=reserved_until,
            status_history=[],
            items=[
                OrderItem(product_id=p.id, product_name=p.name, unit_price=p.price, quantity=i.quantity)
                for i, p in lines
            ],
        )
        order_service.set_status(order, status, now)
        for item, product in lines:
            product.stock_quantity -= item.quantity  # reserve
            db.add(product)
        db.add(order)
        orders.append(order)
        grand_total += order.total

    payment = payment_repository.add(
        db,
        Payment(
            checkout_ref=ref,
            user_id=user.id,
            method=data.payment_method,
            amount=grand_total,
            status=PaymentStatus.CASH_ON_DELIVERY if is_cod else PaymentStatus.PENDING,
        ),
    )
    cart_repository.clear(db, user.id)
    db.commit()
    for order in orders:
        db.refresh(order)

    if is_cod:
        for order in orders:
            notification_service.notify(
                db, order.shop.owner_id, "New order",
                f"Order #{order.id} ({len(order.items)} item(s), cash on delivery) from {user.name}.",
                "/shop/dashboard", commit=False,
            )
        db.commit()
    return CheckoutResponse(
        checkout_ref=ref,
        orders=[order_service.to_response(o) for o in orders],
        payment=payment_service.to_response(payment, reserved_until),
    )


def _item_response(item: CartItem) -> CartItemResponse:
    product = item.product
    available = product.active and product.stock_quantity >= item.quantity
    return CartItemResponse(
        id=item.id,
        product_id=product.id,
        product_name=product.name,
        image_url=product.image_url,
        unit_price=float(product.price),
        quantity=item.quantity,
        line_total=round(float(product.price) * item.quantity, 2),
        stock_quantity=product.stock_quantity,
        available=available,
    )


def _require_item(db: Session, item_id: int, user: User) -> CartItem:
    item = cart_repository.find_item(db, item_id, user.id)
    if item is None:
        raise ResourceNotFoundError("Cart item", item_id)
    return item
