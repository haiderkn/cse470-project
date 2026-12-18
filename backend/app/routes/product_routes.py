from fastapi import APIRouter, Depends, status

from app.controllers import product_controller
from app.core.dependencies import bearer_scheme
from app.routes import paths
from app.views.product import ProductResponse

router = APIRouter(prefix=paths.PRODUCTS, tags=["Products (F16, F20)"], dependencies=[Depends(bearer_scheme)])

router.add_api_route(
    "", product_controller.search_products, methods=["GET"],
    response_model=list[ProductResponse], summary="Search across all shops",
)
router.add_api_route(
    "", product_controller.create_product, methods=["POST"],
    response_model=ProductResponse, status_code=status.HTTP_201_CREATED, summary="Add a product (verified shops)",
)
router.add_api_route(
    paths.PRODUCTS_MINE, product_controller.my_products, methods=["GET"],
    response_model=list[ProductResponse], summary="My shop's catalogue",
)
router.add_api_route(
    paths.PRODUCT_BY_ID, product_controller.get_product, methods=["GET"],
    response_model=ProductResponse, summary="One product",
)
router.add_api_route(
    paths.PRODUCT_BY_ID, product_controller.update_product, methods=["PUT"],
    response_model=ProductResponse, summary="Edit a product / stock",
)
router.add_api_route(
    paths.PRODUCT_BY_ID, product_controller.delete_product, methods=["DELETE"],
    status_code=status.HTTP_204_NO_CONTENT, summary="Remove from catalogue",
)
router.add_api_route(
    paths.PRODUCT_IMAGE, product_controller.upload_image, methods=["POST"],
    response_model=ProductResponse, summary="Upload the product photo",
)
