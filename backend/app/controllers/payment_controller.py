from fastapi import Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.models.user import User
from app.services import payment_service
from app.views.order import PaymentResponse, PayRequest


def get_payment(checkout_ref: str, db: Session = Depends(get_db), user: User = Depends(get_current_user)) -> PaymentResponse:
    return payment_service.find(db, checkout_ref, user)


def pay(
    checkout_ref: str, data: PayRequest, db: Session = Depends(get_db), user: User = Depends(get_current_user)
) -> PaymentResponse:
    """Sandbox bKash or card payment for a checkout."""
    return payment_service.pay(db, checkout_ref, data, user)
