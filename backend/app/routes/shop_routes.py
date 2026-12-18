from fastapi import APIRouter, Depends, status

from app.controllers import shop_controller
from app.core.dependencies import bearer_scheme
from app.routes import paths
from app.views.shop import ShopResponse

router = APIRouter(prefix=paths.SHOPS, tags=["Pet shops (F19)"], dependencies=[Depends(bearer_scheme)])

router.add_api_route(
    "", shop_controller.search_shops, methods=["GET"], response_model=list[ShopResponse], summary="Verified shops"
)
router.add_api_route(
    "", shop_controller.register_shop, methods=["POST"],
    response_model=ShopResponse, status_code=status.HTTP_201_CREATED, summary="Register my shop",
)
router.add_api_route(
    paths.SHOPS_MINE, shop_controller.my_shop, methods=["GET"], response_model=ShopResponse, summary="My shop"
)
router.add_api_route(
    paths.SHOPS_ADMIN, shop_controller.all_shops_admin, methods=["GET"],
    response_model=list[ShopResponse], summary="Admin: all shops",
)
router.add_api_route(
    paths.SHOP_BY_ID, shop_controller.get_shop, methods=["GET"], response_model=ShopResponse, summary="One shop"
)
router.add_api_route(
    paths.SHOP_BY_ID, shop_controller.update_shop, methods=["PUT"], response_model=ShopResponse, summary="Edit my shop"
)
router.add_api_route(
    paths.SHOP_VERIFY, shop_controller.verify_shop, methods=["PUT"],
    response_model=ShopResponse, summary="Admin: verify or reject a shop",
)
