from fastapi import APIRouter, Depends, status

from app.controllers import cart_controller
from app.core.dependencies import bearer_scheme
from app.routes import paths
from app.views.cart import CartResponse, CheckoutResponse

router = APIRouter(prefix=paths.CART, tags=["Cart & checkout (F16)"], dependencies=[Depends(bearer_scheme)])

router.add_api_route("", cart_controller.get_cart, methods=["GET"], response_model=CartResponse, summary="My cart")
router.add_api_route(
    paths.CART_ITEMS, cart_controller.add_item, methods=["POST"], response_model=CartResponse, summary="Add to cart"
)
router.add_api_route(
    paths.CART_ITEM_BY_ID, cart_controller.update_item, methods=["PUT"],
    response_model=CartResponse, summary="Change quantity",
)
router.add_api_route(
    paths.CART_ITEM_BY_ID, cart_controller.remove_item, methods=["DELETE"],
    response_model=CartResponse, summary="Remove from cart",
)
router.add_api_route(
    paths.CART_CHECKOUT, cart_controller.checkout, methods=["POST"],
    response_model=CheckoutResponse, status_code=status.HTTP_201_CREATED,
    summary="Check out: one order per shop, stock reserved",
)
