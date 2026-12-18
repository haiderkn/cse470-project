from fastapi import APIRouter, Depends

from app.controllers import order_controller
from app.core.dependencies import bearer_scheme
from app.routes import paths
from app.views.order import OrderResponse

router = APIRouter(prefix=paths.ORDERS, tags=["Orders & tracking (F17)"], dependencies=[Depends(bearer_scheme)])

router.add_api_route(
    paths.ORDERS_ME, order_controller.my_orders, methods=["GET"],
    response_model=list[OrderResponse], summary="My orders",
)
router.add_api_route(
    paths.ORDERS_SHOP, order_controller.shop_orders, methods=["GET"],
    response_model=list[OrderResponse], summary="Shop owner: incoming orders",
)
router.add_api_route(
    paths.ORDER_BY_ID, order_controller.get_order, methods=["GET"],
    response_model=OrderResponse, summary="One order with tracking history",
)
router.add_api_route(
    paths.ORDER_STATUS, order_controller.update_status, methods=["PUT"],
    response_model=OrderResponse, summary="Shop owner: update status",
)
router.add_api_route(
    paths.ORDER_CANCEL, order_controller.cancel_order, methods=["POST"],
    response_model=OrderResponse, summary="Customer: cancel before shipping",
)
