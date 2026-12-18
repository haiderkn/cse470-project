"""Business logic for the centralized medical history of each pet (F10).

Entries also arrive automatically from other features: consultation notes (F2),
prescriptions (F7) and AI screenings (F6).
"""
from sqlalchemy.orm import Session

from app.core.exceptions import ForbiddenError, ResourceNotFoundError
from app.models.health_record import HealthRecord, RecordType
from app.models.user import User
from app.repositories import health_record_repository
from app.services import notification_service, pet_service
from app.views.health_record import HealthRecordRequest


def list_for_pet(
    db: Session, pet_id: int, user: User, record_type: RecordType | None
) -> list[HealthRecord]:
    pet_service.require_viewable(db, pet_id, user)
    return health_record_repository.find_by_pet(db, pet_id, record_type)


def create(db: Session, data: HealthRecordRequest, user: User) -> HealthRecord:
    pet = pet_service.require_viewable(db, data.pet_id, user)
    record = health_record_repository.save(
        db,
        HealthRecord(
            pet_id=pet.id,
            record_type=data.record_type,
            title=data.title.strip(),
            details=data.details,
            record_date=data.record_date,
            vet_name=data.vet_name or (user.name if pet.owner_id != user.id else None),
            created_by_id=user.id,
        ),
    )
    if pet.owner_id != user.id:
        notification_service.notify(
            db, pet.owner_id, "Health record updated",
            f"{user.name} added '{record.title}' to {pet.name}'s record.", f"/pets/{pet.id}",
        )
    return record


def delete(db: Session, record_id: int, user: User) -> None:
    record = health_record_repository.find_by_id(db, record_id)
    if record is None:
        raise ResourceNotFoundError("Health record", record_id)
    pet = pet_service.require_viewable(db, record.pet_id, user)
    if user.id not in {pet.owner_id, record.created_by_id}:
        raise ForbiddenError("Only the pet's owner or the record's author can delete it")
    if record.prescription_id is not None:
        raise ForbiddenError("Prescription entries can't be deleted from the record")
    health_record_repository.delete(db, record)
