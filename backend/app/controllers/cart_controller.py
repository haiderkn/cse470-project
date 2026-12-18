from fastapi import Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.models.user import User
from app.services import cart_service
from app.views.cart import AddToCartRequest, CartResponse, CheckoutRequest, CheckoutResponse, UpdateCartItemRequest


def get_cart(db: Session = Depends(get_db), user: User = Depends(get_current_user)) -> CartResponse:
    """My cart, grouped by shop."""
    return cart_service.get_cart(db, user)


def add_item(data: AddToCartRequest, db: Session = Depends(get_db), user: User = Depends(get_current_user)) -> CartResponse:
    return cart_service.add(db, data, user)


def update_item(
    item_id: int, data: UpdateCartItemRequest, db: Session = Depends(get_db), user: User = Depends(get_current_user)
) -> CartResponse:
    return cart_service.update_item(db, item_id, data, user)


def remove_item(item_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)) -> CartResponse:
    return cart_service.remove_item(db, item_id, user)


def checkout(
    data: CheckoutRequest, db: Session = Depends(get_db), user: User = Depends(get_current_user)
) -> CheckoutResponse:
    """One order per shop; stock is reserved immediately."""
    return cart_service.checkout(db, data, user)
