from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.role import Role
from app.models.user import User


def find_by_id(db: Session, user_id: int) -> User | None:
    return db.get(User, user_id)


def find_by_email(db: Session, email: str) -> User | None:
    return db.scalar(select(User).where(User.email == email))


def find_by_id(db: Session, user_id: int) -> User | None:
    return db.scalar(select(User).where(User.id == user_id))


def exists_by_email(db: Session, email: str) -> bool:
    return find_by_email(db, email) is not None


def find_by_role(db: Session, role: Role) -> list[User]:
    return list(db.scalars(select(User).where(User.role == role)))


def find_with_location(db: Session) -> list[User]:
    """Users who saved a home location (used for nearby alerts)."""
    stmt = select(User).where(User.latitude.is_not(None), User.longitude.is_not(None))
    return list(db.scalars(stmt))


def save(db: Session, user: User) -> User:
    db.add(user)
    db.commit()
    db.refresh(user)
    return user
