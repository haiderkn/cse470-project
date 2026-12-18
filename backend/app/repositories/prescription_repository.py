from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.prescription import Prescription


def find_by_id(db: Session, prescription_id: int) -> Prescription | None:
    return db.get(Prescription, prescription_id)


def find_by_pet(db: Session, pet_id: int) -> list[Prescription]:
    stmt = select(Prescription).where(Prescription.pet_id == pet_id).order_by(Prescription.issued_at.desc())
    return list(db.scalars(stmt).unique())


def find_by_vet(db: Session, vet_id: int) -> list[Prescription]:
    stmt = select(Prescription).where(Prescription.vet_id == vet_id).order_by(Prescription.issued_at.desc())
    return list(db.scalars(stmt).unique())


def add(db: Session, prescription: Prescription) -> Prescription:
    db.add(prescription)
    db.flush()  # assigns the id so reminders and records can link to it
    return prescription
