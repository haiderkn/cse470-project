from datetime import datetime

from sqlalchemy import exists, func, select
from sqlalchemy.orm import Session

from app.models.order import Order, OrderStatus
from app.models.order_item import OrderItem

SOLD_STATUSES = {OrderStatus.PLACED, OrderStatus.CONFIRMED, OrderStatus.SHIPPED, OrderStatus.DELIVERED}


def find_by_id(db: Session, order_id: int) -> Order | None:
    return db.get(Order, order_id)


def find_by_customer(db: Session, customer_id: int) -> list[Order]:
    stmt = select(Order).where(Order.customer_id == customer_id).order_by(Order.created_at.desc(), Order.id.desc())
    return list(db.scalars(stmt).unique())


def find_by_shop(db: Session, shop_id: int, status: OrderStatus | None = None) -> list[Order]:
    stmt = select(Order).where(Order.shop_id == shop_id, Order.status != OrderStatus.PENDING_PAYMENT)
    if status is not None:
        stmt = stmt.where(Order.status == status)
    return list(db.scalars(stmt.order_by(Order.created_at.desc(), Order.id.desc())).unique())


def find_by_checkout(db: Session, checkout_ref: str) -> list[Order]:
    stmt = select(Order).where(Order.checkout_ref == checkout_ref).order_by(Order.id)
    return list(db.scalars(stmt).unique())


def find_expired_reservations(db: Session, now: datetime) -> list[Order]:
    stmt = select(Order).where(
        Order.status == OrderStatus.PENDING_PAYMENT, Order.reserved_until < now
    )
    return list(db.scalars(stmt).unique())


def has_delivered_order(db: Session, customer_id: int, shop_id: int) -> bool:
    stmt = select(Order.id).where(
        Order.customer_id == customer_id,
        Order.shop_id == shop_id,
        Order.status == OrderStatus.DELIVERED,
    )
    return db.scalar(select(exists(stmt))) or False


def sold_orders_for_shop(db: Session, shop_id: int) -> list[Order]:
    stmt = select(Order).where(Order.shop_id == shop_id, Order.status.in_(SOLD_STATUSES))
    return list(db.scalars(stmt).unique())


def best_sellers(db: Session, shop_id: int, limit: int = 5) -> list[tuple]:
    """(product_id, product_name, quantity, revenue) ranked by units sold."""
    stmt = (
        select(
            OrderItem.product_id,
            OrderItem.product_name,
            func.sum(OrderItem.quantity),
            func.sum(OrderItem.quantity * OrderItem.unit_price),
        )
        .join(Order, Order.id == OrderItem.order_id)
        .where(Order.shop_id == shop_id, Order.status.in_(SOLD_STATUSES))
        .group_by(OrderItem.product_id, OrderItem.product_name)
        .order_by(func.sum(OrderItem.quantity).desc())
        .limit(limit)
    )
    return list(db.execute(stmt).all())


def save(db: Session, order: Order) -> Order:
    db.add(order)
    db.commit()
    db.refresh(order)
    return order
