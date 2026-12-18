from fastapi import Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import get_current_user, require_roles
from app.models.role import Role
from app.models.user import User
from app.services import shop_service
from app.views.shop import ShopRequest, ShopResponse
from app.views.verification import VerificationRequest


def search_shops(
    q: str | None = None,
    area: str | None = None,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
) -> list[ShopResponse]:
    """Verified shops."""
    return shop_service.search(db, q, area)


def get_shop(shop_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)) -> ShopResponse:
    return shop_service.find_one(db, shop_id, user)


def my_shop(db: Session = Depends(get_db), user: User = Depends(get_current_user)) -> ShopResponse:
    """404 until the shop is registered."""
    return shop_service.find_mine(db, user)


def register_shop(
    data: ShopRequest, db: Session = Depends(get_db), user: User = Depends(get_current_user)
) -> ShopResponse:
    """Shop owners; the shop starts PENDING until an admin verifies it."""
    return shop_service.register(db, data, user)


def update_shop(
    shop_id: int, data: ShopRequest, db: Session = Depends(get_db), user: User = Depends(get_current_user)
) -> ShopResponse:
    return shop_service.update(db, shop_id, data, user)


def all_shops_admin(db: Session = Depends(get_db), _: User = Depends(require_roles(Role.ADMIN))) -> list[ShopResponse]:
    return shop_service.find_all_for_admin(db)


def verify_shop(
    shop_id: int,
    data: VerificationRequest,
    db: Session = Depends(get_db),
    _: User = Depends(require_roles(Role.ADMIN)),
) -> ShopResponse:
    return shop_service.verify(db, shop_id, data)
