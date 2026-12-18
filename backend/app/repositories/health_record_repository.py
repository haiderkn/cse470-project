from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.health_record import HealthRecord, RecordType


def find_by_id(db: Session, record_id: int) -> HealthRecord | None:
    return db.get(HealthRecord, record_id)


def find_by_pet(db: Session, pet_id: int, record_type: RecordType | None = None) -> list[HealthRecord]:
    stmt = select(HealthRecord).where(HealthRecord.pet_id == pet_id)
    if record_type is not None:
        stmt = stmt.where(HealthRecord.record_type == record_type)
    stmt = stmt.order_by(HealthRecord.record_date.desc(), HealthRecord.id.desc())
    return list(db.scalars(stmt))


def find_by_appointment(db: Session, appointment_id: int) -> HealthRecord | None:
    return db.scalar(select(HealthRecord).where(HealthRecord.appointment_id == appointment_id))


def allergies_for(db: Session, pet_ids: list[int]) -> dict[int, list[str]]:
    if not pet_ids:
        return {}
    stmt = select(HealthRecord.pet_id, HealthRecord.title).where(
        HealthRecord.pet_id.in_(pet_ids), HealthRecord.record_type == RecordType.ALLERGY
    )
    result: dict[int, list[str]] = {}
    for pet_id, title in db.execute(stmt):
        result.setdefault(pet_id, []).append(title)
    return result


def add(db: Session, record: HealthRecord) -> HealthRecord:
    """Add without committing (saved together with the caller's changes)."""
    db.add(record)
    return record


def save(db: Session, record: HealthRecord) -> HealthRecord:
    db.add(record)
    db.commit()
    db.refresh(record)
    return record


def delete(db: Session, record: HealthRecord) -> None:
    db.delete(record)
    db.commit()
