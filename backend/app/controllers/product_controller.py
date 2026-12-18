from fastapi import Depends, File, Query, UploadFile
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.models.product import ProductCategory
from app.models.user import User
from app.services import product_service
from app.views.product import ProductRequest, ProductResponse


def search_products(
    q: str | None = None,
    category: ProductCategory | None = None,
    shop_id: int | None = Query(default=None, alias="shopId"),
    min_price: float | None = Query(default=None, ge=0, alias="minPrice"),
    max_price: float | None = Query(default=None, ge=0, alias="maxPrice"),
    in_stock: bool = Query(default=False, alias="inStock"),
    sort: str = Query(default="new", pattern="^(new|price_asc|price_desc|name)$"),
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
) -> list[ProductResponse]:
    """Products across all verified shops."""
    return product_service.search(db, q, category, shop_id, min_price, max_price, in_stock, sort)


def get_product(product_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)) -> ProductResponse:
    return product_service.find_one(db, product_id, user)


def my_products(db: Session = Depends(get_db), user: User = Depends(get_current_user)) -> list[ProductResponse]:
    return product_service.find_mine(db, user)


def create_product(
    data: ProductRequest, db: Session = Depends(get_db), user: User = Depends(get_current_user)
) -> ProductResponse:
    return product_service.create(db, data, user)


def update_product(
    product_id: int, data: ProductRequest, db: Session = Depends(get_db), user: User = Depends(get_current_user)
) -> ProductResponse:
    return product_service.update(db, product_id, data, user)


def upload_image(
    product_id: int,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> ProductResponse:
    return product_service.upload_image(db, product_id, file, user)


def delete_product(product_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)) -> None:
    product_service.deactivate(db, product_id, user)
