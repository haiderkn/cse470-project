from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.models.cart_item import CartItem


def find_by_user(db: Session, user_id: int) -> list[CartItem]:
    stmt = select(CartItem).where(CartItem.user_id == user_id).order_by(CartItem.added_at)
    return list(db.scalars(stmt).unique())


def find_item(db: Session, item_id: int, user_id: int) -> CartItem | None:
    return db.scalar(select(CartItem).where(CartItem.id == item_id, CartItem.user_id == user_id))


def find_by_product(db: Session, user_id: int, product_id: int) -> CartItem | None:
    return db.scalar(select(CartItem).where(CartItem.user_id == user_id, CartItem.product_id == product_id))


def clear(db: Session, user_id: int) -> None:
    """Delete without committing (part of the checkout transaction)."""
    db.execute(delete(CartItem).where(CartItem.user_id == user_id))


def save(db: Session, item: CartItem) -> CartItem:
    db.add(item)
    db.commit()
    db.refresh(item)
    return item


def delete_item(db: Session, item: CartItem) -> None:
    db.delete(item)
    db.commit()
