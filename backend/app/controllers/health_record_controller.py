from fastapi import Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.models.health_record import HealthRecord, RecordType
from app.models.user import User
from app.services import health_record_service
from app.views.health_record import HealthRecordRequest


def list_records(
    pet_id: int = Query(alias="petId"),
    record_type: RecordType | None = Query(default=None, alias="type"),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> list[HealthRecord]:
    """A pet's medical history, newest first."""
    return health_record_service.list_for_pet(db, pet_id, user, record_type)


def create_record(
    data: HealthRecordRequest, db: Session = Depends(get_db), user: User = Depends(get_current_user)
) -> HealthRecord:
    return health_record_service.create(db, data, user)


def delete_record(record_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)) -> None:
    health_record_service.delete(db, record_id, user)
