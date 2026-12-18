"""Payments in SANDBOX mode: bKash and card (F17).

No real money moves and no real gateway is called. The sandbox follows the
usual test conventions so the full flow, including failures, can be shown:
- bKash: any 11-digit number starting 01 and a 5-digit PIN; PIN 00000 fails
  with "insufficient balance".
- Card: must pass the Luhn check and not be expired; 4000 0000 0000 0002 is
  declined. 4242 4242 4242 4242 always succeeds.
Card numbers, CVCs and PINs are never stored; only masked digits are kept.
"""
import secrets
from datetime import datetime

from sqlalchemy.orm import Session

from app.core.exceptions import BadRequestError, ResourceNotFoundError
from app.core.timeutils import as_utc, utc_now
from app.models.order import OrderStatus, PaymentMethod
from app.models.payment import Payment, PaymentStatus
from app.models.user import User
from app.repositories import order_repository, payment_repository
from app.services import notification_service, order_service
from app.views.order import PaymentResponse, PayRequest

DECLINED_TEST_CARD = "4000000000000002"
INSUFFICIENT_BALANCE_PIN = "00000"


def find(db: Session, checkout_ref: str, user: User) -> PaymentResponse:
    payment = _require_own(db, checkout_ref, user)
    return to_response(payment, _reserved_until(db, checkout_ref))


def pay(db: Session, checkout_ref: str, data: PayRequest, user: User) -> PaymentResponse:
    payment = _require_own(db, checkout_ref, user)
    if payment.status != PaymentStatus.PENDING:
        raise BadRequestError(f"This payment is already {payment.status.value.lower().replace('_', ' ')}")

    orders = order_repository.find_by_checkout(db, checkout_ref)
    reserved_until = _reserved_until(db, checkout_ref)
    if any(o.status != OrderStatus.PENDING_PAYMENT for o in orders) or (
        reserved_until is not None and reserved_until < utc_now()
    ):
        order_service.expire_unpaid_orders(db)
        raise BadRequestError("The reservation expired. Your items were released; please check out again.")

    try:
        if payment.method == PaymentMethod.BKASH:
            payer = _charge_bkash(payment, data)
        elif payment.method == PaymentMethod.CARD:
            payer = _charge_card(payment, data)
        else:
            raise BadRequestError("Cash-on-delivery orders are paid to the courier")
    except BadRequestError:
        if payment.failure_reason:  # a gateway decline: keep it on record
            db.add(payment)
            db.commit()
        raise

    now = utc_now()
    payment.status = PaymentStatus.PAID
    payment.transaction_id = f"SBX{now.strftime('%y%m%d')}{secrets.token_hex(4).upper()}"
    payment.payer_reference = payer
    payment.failure_reason = None
    payment.paid_at = now
    db.add(payment)
    for order in orders:
        order_service.set_status(order, OrderStatus.PLACED, now)
        order.is_paid = True
        order.reserved_until = None
        db.add(order)
        notification_service.notify(
            db, order.shop.owner_id, "New paid order",
            f"Order #{order.id} from {user.name} was paid by {payment.method.value.title()}.",
            "/shop/dashboard", commit=False,
        )
    notification_service.notify(
        db, user.id, "Payment successful",
        f"Paid ৳{payment.amount} (transaction {payment.transaction_id}). Your {len(orders)} order(s) are placed.",
        "/orders", commit=False,
    )
    db.commit()
    db.refresh(payment)
    return to_response(payment, None)


def to_response(payment: Payment, expires_at: datetime | None) -> PaymentResponse:
    return PaymentResponse(
        checkout_ref=payment.checkout_ref,
        method=payment.method,
        amount=float(payment.amount),
        status=payment.status,
        transaction_id=payment.transaction_id,
        payer_reference=payment.payer_reference,
        failure_reason=payment.failure_reason,
        expires_at=as_utc(expires_at) if payment.status == PaymentStatus.PENDING else None,
        paid_at=as_utc(payment.paid_at),
    )


def luhn_valid(number: str) -> bool:
    digits = [int(d) for d in number]
    checksum = 0
    for index, digit in enumerate(reversed(digits)):
        if index % 2 == 1:
            digit *= 2
            if digit > 9:
                digit -= 9
        checksum += digit
    return checksum % 10 == 0


def _charge_bkash(payment: Payment, data: PayRequest) -> str:
    if not data.wallet_number or not data.pin:
        raise BadRequestError("Enter your bKash number and PIN")
    if data.pin == INSUFFICIENT_BALANCE_PIN:
        _fail(payment, "Insufficient balance in the bKash account (sandbox)")
    return f"{data.wallet_number[:3]}*****{data.wallet_number[-3:]}"


def _charge_card(payment: Payment, data: PayRequest) -> str:
    number = "".join(ch for ch in (data.card_number or "") if ch.isdigit())
    if not number or not data.expiry or not data.cvc or not data.card_holder:
        raise BadRequestError("Enter the card number, expiry, CVC and name on card")
    if not 13 <= len(number) <= 19 or not luhn_valid(number):
        raise BadRequestError("That card number isn't valid")
    month, year = (int(x) for x in data.expiry.split("/"))
    today = utc_now()
    if (2000 + year, month) < (today.year, today.month):
        raise BadRequestError("This card has expired")
    if number == DECLINED_TEST_CARD:
        _fail(payment, "The card was declined by the issuer (sandbox)")
    return f"**** {number[-4:]}"


def _fail(payment: Payment, reason: str) -> None:
    """Record the failure but keep the payment PENDING so the customer can retry."""
    payment.failure_reason = reason
    raise BadRequestError(reason)


def _reserved_until(db: Session, checkout_ref: str) -> datetime | None:
    times = [as_utc(o.reserved_until) for o in order_repository.find_by_checkout(db, checkout_ref) if o.reserved_until]
    return min(times) if times else None


def _require_own(db: Session, checkout_ref: str, user: User) -> Payment:
    payment = payment_repository.find_by_ref(db, checkout_ref)
    if payment is None or payment.user_id != user.id:
        raise ResourceNotFoundError("Payment", checkout_ref)
    return payment
