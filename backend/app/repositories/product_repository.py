from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.models.pet_shop import PetShop
from app.models.product import Product, ProductCategory
from app.models.verification_status import VerificationStatus


def find_by_id(db: Session, product_id: int) -> Product | None:
    return db.get(Product, product_id)


def find_many_for_update(db: Session, product_ids: list[int]) -> dict[int, Product]:
    """Lock the rows so two checkouts can't sell the same last unit."""
    if not product_ids:
        return {}
    stmt = (
        select(Product)
        .where(Product.id.in_(product_ids))
        .order_by(Product.id)
        .with_for_update(of=Product)
        .execution_options(populate_existing=True)
    )
    return {p.id: p for p in db.scalars(stmt).unique()}


def search(
    db: Session,
    q: str | None,
    category: ProductCategory | None,
    shop_id: int | None,
    min_price: float | None,
    max_price: float | None,
    in_stock: bool,
    sort: str,
) -> list[Product]:
    stmt = (
        select(Product)
        .join(PetShop, PetShop.id == Product.shop_id)
        .where(Product.active.is_(True), PetShop.verification_status == VerificationStatus.VERIFIED)
    )
    if q:
        pattern = f"%{q.strip()}%"
        stmt = stmt.where(or_(Product.name.ilike(pattern), Product.description.ilike(pattern)))
    if category is not None:
        stmt = stmt.where(Product.category == category)
    if shop_id is not None:
        stmt = stmt.where(Product.shop_id == shop_id)
    if min_price is not None:
        stmt = stmt.where(Product.price >= min_price)
    if max_price is not None:
        stmt = stmt.where(Product.price <= max_price)
    if in_stock:
        stmt = stmt.where(Product.stock_quantity > 0)
    order = {
        "price_asc": Product.price.asc(),
        "price_desc": Product.price.desc(),
        "name": Product.name.asc(),
    }.get(sort, Product.created_at.desc())
    return list(db.scalars(stmt.order_by(order, Product.id).limit(500)).unique())


def find_by_shop(db: Session, shop_id: int, include_inactive: bool = True) -> list[Product]:
    stmt = select(Product).where(Product.shop_id == shop_id)
    if not include_inactive:
        stmt = stmt.where(Product.active.is_(True))
    return list(db.scalars(stmt.order_by(Product.name)).unique())


def find_low_stock(db: Session, shop_id: int, threshold: int) -> list[Product]:
    stmt = (
        select(Product)
        .where(Product.shop_id == shop_id, Product.active.is_(True), Product.stock_quantity <= threshold)
        .order_by(Product.stock_quantity, Product.name)
    )
    return list(db.scalars(stmt).unique())


def save(db: Session, product: Product) -> Product:
    db.add(product)
    db.commit()
    db.refresh(product)
    return product
