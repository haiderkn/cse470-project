from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.pet import Pet


def find_by_id(db: Session, pet_id: int) -> Pet | None:
    return db.get(Pet, pet_id)


def find_by_owner(db: Session, owner_id: int) -> list[Pet]:
    return list(db.scalars(select(Pet).where(Pet.owner_id == owner_id).order_by(Pet.name)))


def save(db: Session, pet: Pet) -> Pet:
    db.add(pet)
    db.commit()
    db.refresh(pet)
    return pet


def delete(db: Session, pet: Pet) -> None:
    db.delete(pet)
    db.commit()
