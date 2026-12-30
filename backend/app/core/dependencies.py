"""Reusable FastAPI dependencies (the "security filter" of this app)."""
from collections.abc import Callable

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.exceptions import ForbiddenError, UnauthorizedError
from app.core.security import decode_access_token
from app.models.role import Role
from app.models.user import User
from app.repositories import user_repository

# auto_error=False so *we* return our JSON 401 instead of FastAPI's default 403.
# It also adds the "Authorize" button to Swagger UI.
bearer_scheme = HTTPBearer(auto_error=False)


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> User:
    """Resolve `Authorization: Bearer <jwt>` to a User, or raise 401."""
    if credentials is None:
        raise UnauthorizedError("Authentication required")
    user = user_from_token(db, credentials.credentials)
    if user is None:
        raise UnauthorizedError("Invalid or expired token")
    return user


def user_from_token(db: Session, token: str | None) -> User | None:
    """Used by WebSockets, which pass the JWT as a ?token= query parameter."""
    if not token:
        return None
    email = decode_access_token(token)
    if email is None:
        return None
    return user_repository.find_by_email(db, email)


def require_roles(*roles: Role) -> Callable[..., User]:
    """Dependency factory: `user: User = Depends(require_roles(Role.ADMIN))`."""

    def guard(user: User = Depends(get_current_user)) -> User:
        if user.role not in roles:
            allowed = ", ".join(r.value for r in roles)
            raise ForbiddenError(f"Only these roles can do this: {allowed}")
        return user

    return guard
