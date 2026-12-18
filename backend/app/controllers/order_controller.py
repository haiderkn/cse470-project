from fastapi import Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.models.order import OrderStatus
from app.models.user import User
from app.services import order_service
from app.views.order import OrderResponse, OrderStatusRequest


def my_orders(db: Session = Depends(get_db), user: User = Depends(get_current_user)) -> list[OrderResponse]:
    return order_service.find_mine(db, user)


def shop_orders(
    status: OrderStatus | None = Query(default=None),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> list[OrderResponse]:
    """Incoming orders for my shop."""
    return order_service.find_for_my_shop(db, user, status)


def get_order(order_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)) -> OrderResponse:
    return order_service.find_one(db, order_id, user)


def update_status(
    order_id: int, data: OrderStatusRequest, db: Session = Depends(get_db), user: User = Depends(get_current_user)
) -> OrderResponse:
    """Shop owner: move to the next step, or cancel before shipping."""
    return order_service.update_status(db, order_id, data.status, user)


def cancel_order(order_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)) -> OrderResponse:
    return order_service.cancel_by_customer(db, order_id, user)
