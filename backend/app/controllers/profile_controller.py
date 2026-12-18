from fastapi import Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.models.user import User
from app.services import profile_service
from app.views.profile import ProfileRequest


def get_my_profile(user: User = Depends(get_current_user)) -> User:
    return profile_service.get(user)


def update_my_profile(
    data: ProfileRequest, db: Session = Depends(get_db), user: User = Depends(get_current_user)
) -> User:
    return profile_service.update(db, data, user)
