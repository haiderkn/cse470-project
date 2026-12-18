from fastapi import APIRouter, Depends

from app.controllers import payment_controller
from app.core.dependencies import bearer_scheme
from app.routes import paths
from app.views.order import PaymentResponse

router = APIRouter(prefix=paths.PAYMENTS, tags=["Payments (F17)"], dependencies=[Depends(bearer_scheme)])

router.add_api_route(
    paths.PAYMENT_BY_REF, payment_controller.get_payment, methods=["GET"],
    response_model=PaymentResponse, summary="Payment status of a checkout",
)
router.add_api_route(
    paths.PAYMENT_PAY, payment_controller.pay, methods=["POST"],
    response_model=PaymentResponse, summary="Pay with bKash or card (sandbox)",
)
