from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.shelter import Shelter


def find_by_id(db: Session, shelter_id: int) -> Shelter | None:
    return db.get(Shelter, shelter_id)


def find_by_user(db: Session, user_id: int) -> Shelter | None:
    return db.scalar(select(Shelter).where(Shelter.user_id == user_id))


def find_all(db: Session) -> list[Shelter]:
    return list(db.scalars(select(Shelter).order_by(Shelter.verification_status, Shelter.created_at.desc())))


def save(db: Session, shelter: Shelter) -> Shelter:
    db.add(shelter)
    db.commit()
    db.refresh(shelter)
    return shelter