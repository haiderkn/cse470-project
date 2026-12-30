from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.models.pet_shop import PetShop
from app.models.verification_status import VerificationStatus


def find_by_id(db: Session, shop_id: int) -> PetShop | None:
    return db.get(PetShop, shop_id)


def find_by_owner(db: Session, owner_id: int) -> PetShop | None:
    return db.scalar(select(PetShop).where(PetShop.owner_id == owner_id))


def search_verified(db: Session, q: str | None, area: str | None) -> list[PetShop]:
    stmt = select(PetShop).where(PetShop.verification_status == VerificationStatus.VERIFIED)
    if q:
        pattern = f"%{q.strip()}%"
        stmt = stmt.where(or_(PetShop.name.ilike(pattern), PetShop.description.ilike(pattern)))
    if area:
        stmt = stmt.where(PetShop.area.ilike(f"%{area.strip()}%"))
    return list(db.scalars(stmt.order_by(PetShop.name)))


def find_all(db: Session) -> list[PetShop]:
    return list(db.scalars(select(PetShop).order_by(PetShop.verification_status, PetShop.created_at.desc())))


def save(db: Session, shop: PetShop) -> PetShop:
    db.add(shop)
    db.commit()
    db.refresh(shop)
    return shop
