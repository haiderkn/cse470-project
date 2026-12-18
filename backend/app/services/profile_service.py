"""Business logic for the pet owner's own profile (F9)."""
from sqlalchemy.orm import Session

from app.models.user import User
from app.repositories import user_repository
from app.views.profile import ProfileRequest


def get(user: User) -> User:
    return user


def update(db: Session, data: ProfileRequest, user: User) -> User:
    user.name = data.name.strip()
    user.phone = data.phone
    user.address = data.address
    user.area = data.area
    user.latitude = data.latitude
    user.longitude = data.longitude
    return user_repository.save(db, user)
