from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.payment import Payment


def find_by_ref(db: Session, checkout_ref: str) -> Payment | None:
    return db.scalar(select(Payment).where(Payment.checkout_ref == checkout_ref))


def add(db: Session, payment: Payment) -> Payment:
    db.add(payment)
    return payment


def save(db: Session, payment: Payment) -> Payment:
    db.add(payment)
    db.commit()
    db.refresh(payment)
    return payment
