"""Pet shop registration and admin verification (F19)."""
from sqlalchemy.orm import Session

from app.core.exceptions import ConflictError, ForbiddenError, ResourceNotFoundError
from app.models.pet_shop import PetShop
from app.models.review import ReviewTarget
from app.models.role import Role
from app.models.user import User
from app.models.verification_status import VerificationStatus
from app.repositories import review_repository, shop_repository, user_repository
from app.services import notification_service
from app.views.shop import ShopRequest, ShopResponse
from app.views.verification import VerificationRequest


def search(db: Session, q: str | None, area: str | None) -> list[ShopResponse]:
    return _responses(db, shop_repository.search_verified(db, q, area))


def find_one(db: Session, shop_id: int, user: User) -> ShopResponse:
    shop = _require(db, shop_id)
    visible = shop.verification_status == VerificationStatus.VERIFIED or shop.owner_id == user.id or user.role == Role.ADMIN
    if not visible:
        raise ResourceNotFoundError("Shop", shop_id)
    return _responses(db, [shop])[0]


def find_mine(db: Session, user: User) -> ShopResponse:
    return _responses(db, [require_own(db, user)])[0]


def register(db: Session, data: ShopRequest, user: User) -> ShopResponse:
    if user.role != Role.SHOP_OWNER:
        raise ForbiddenError("Only shop-owner accounts can register a shop")
    if shop_repository.find_by_owner(db, user.id):
        raise ConflictError("You have already registered a shop")
    shop = PetShop(owner_id=user.id)
    _apply(shop, data)
    shop = shop_repository.save(db, shop)
    for admin in _admins(db):
        notification_service.notify(
            db, admin, "New shop to verify", f"{shop.name} applied to sell on PetCare BD.", "/admin/shop", commit=False
        )
    db.commit()
    return _responses(db, [shop])[0]


def update(db: Session, shop_id: int, data: ShopRequest, user: User) -> ShopResponse:
    shop = _require(db, shop_id)
    if shop.owner_id != user.id:
        raise ForbiddenError("You can only edit your own shop")
    licence_changed = shop.trade_license_no != data.trade_license_no.strip()
    _apply(shop, data)
    if licence_changed and shop.verification_status == VerificationStatus.REJECTED:
        shop.verification_status = VerificationStatus.PENDING  # resubmitted for review
    return _responses(db, [shop_repository.save(db, shop)])[0]


def find_all_for_admin(db: Session) -> list[ShopResponse]:
    return _responses(db, shop_repository.find_all(db))


def verify(db: Session, shop_id: int, data: VerificationRequest) -> ShopResponse:
    shop = _require(db, shop_id)
    shop.verification_status = data.status
    shop.review_note = data.note
    shop_repository.save(db, shop)
    message = f"Your shop '{shop.name}' is now {data.status.value.lower()}."
    if data.note:
        message += f" Note from admin: {data.note}"
    notification_service.notify(db, shop.owner_id, "Shop verification", message, "/shop/dashboard", email=True)
    return _responses(db, [shop])[0]


def require_own(db: Session, user: User) -> PetShop:
    shop = shop_repository.find_by_owner(db, user.id)
    if shop is None:
        raise ResourceNotFoundError("Shop for user", user.id)
    return shop


def require_verified_own(db: Session, user: User) -> PetShop:
    shop = require_own(db, user)
    if shop.verification_status != VerificationStatus.VERIFIED:
        raise ForbiddenError("Your shop must be verified by an admin before listing products")
    return shop


def _apply(shop: PetShop, data: ShopRequest) -> None:
    shop.name = data.name.strip()
    shop.trade_license_no = data.trade_license_no.strip()
    shop.address = data.address.strip()
    shop.area = data.area.strip()
    shop.phone = data.phone.strip()
    shop.description = data.description


def _responses(db: Session, shops: list[PetShop]) -> list[ShopResponse]:
    stats = review_repository.rating_stats(db, ReviewTarget.SHOP, [s.id for s in shops])
    responses = []
    for shop in shops:
        response = ShopResponse.model_validate(shop)
        if shop.id in stats:
            response.rating, response.review_count = stats[shop.id]
        responses.append(response)
    return responses


def _admins(db: Session) -> list[int]:
    return [u.id for u in user_repository.find_by_role(db, Role.ADMIN)]


def _require(db: Session, shop_id: int) -> PetShop:
    shop = shop_repository.find_by_id(db, shop_id)
    if shop is None:
        raise ResourceNotFoundError("Shop", shop_id)
    return shop
