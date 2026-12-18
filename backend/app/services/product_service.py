"""Product catalogue & inventory for verified shops (F20), and product search (F16)."""
from decimal import Decimal

from fastapi import UploadFile
from sqlalchemy.orm import Session

from app.core.exceptions import ForbiddenError, ResourceNotFoundError
from app.core.storage import save_upload
from app.models.product import Product, ProductCategory
from app.models.role import Role
from app.models.user import User
from app.models.verification_status import VerificationStatus
from app.repositories import product_repository
from app.services import shop_service
from app.views.product import ProductRequest, ProductResponse

SORTS = {"new", "price_asc", "price_desc", "name"}


def search(
    db: Session,
    q: str | None,
    category: ProductCategory | None,
    shop_id: int | None,
    min_price: float | None,
    max_price: float | None,
    in_stock: bool,
    sort: str,
) -> list[ProductResponse]:
    products = product_repository.search(db, q, category, shop_id, min_price, max_price, in_stock, sort)
    return [to_response(p) for p in products]


def find_one(db: Session, product_id: int, user: User) -> ProductResponse:
    product = _require(db, product_id)
    is_owner = product.shop.owner_id == user.id
    public = product.active and product.shop.verification_status == VerificationStatus.VERIFIED
    if not (public or is_owner or user.role == Role.ADMIN):
        raise ResourceNotFoundError("Product", product_id)
    return to_response(product)


def find_mine(db: Session, user: User) -> list[ProductResponse]:
    shop = shop_service.require_own(db, user)
    return [to_response(p) for p in product_repository.find_by_shop(db, shop.id)]


def create(db: Session, data: ProductRequest, user: User) -> ProductResponse:
    shop = shop_service.require_verified_own(db, user)
    product = Product(shop_id=shop.id)
    _apply(product, data)
    return to_response(product_repository.save(db, product))


def update(db: Session, product_id: int, data: ProductRequest, user: User) -> ProductResponse:
    product = _require_own(db, product_id, user)
    _apply(product, data)
    return to_response(product_repository.save(db, product))


def upload_image(db: Session, product_id: int, file: UploadFile, user: User) -> ProductResponse:
    product = _require_own(db, product_id, user)
    product.image_url = save_upload(file, "products")
    return to_response(product_repository.save(db, product))


def deactivate(db: Session, product_id: int, user: User) -> None:
    """Hide from the catalogue; past orders keep their copy of the product."""
    product = _require_own(db, product_id, user)
    product.active = False
    product_repository.save(db, product)


def to_response(product: Product) -> ProductResponse:
    return ProductResponse(
        id=product.id,
        shop_id=product.shop_id,
        shop_name=product.shop.name,
        name=product.name,
        category=product.category,
        description=product.description,
        price=float(product.price),
        stock_quantity=product.stock_quantity,
        in_stock=product.stock_quantity > 0,
        image_url=product.image_url,
        active=product.active,
        created_at=product.created_at,
    )


def _apply(product: Product, data: ProductRequest) -> None:
    product.name = data.name.strip()
    product.category = data.category
    product.description = data.description
    product.price = Decimal(str(data.price))
    product.stock_quantity = data.stock_quantity
    product.active = data.active


def _require(db: Session, product_id: int) -> Product:
    product = product_repository.find_by_id(db, product_id)
    if product is None:
        raise ResourceNotFoundError("Product", product_id)
    return product


def _require_own(db: Session, product_id: int, user: User) -> Product:
    product = _require(db, product_id)
    if product.shop.owner_id != user.id:
        raise ForbiddenError("This product belongs to another shop")
    return product
