from fastapi import Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.models.user import User
from app.services import care_task_service
from app.views.care_task import CareTaskRequest, CareTaskResponse


def list_tasks(
    pet_id: int = Query(alias="petId"),
    include_done: bool = Query(default=True, alias="includeDone"),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> list[CareTaskResponse]:
    return care_task_service.list_for_pet(db, pet_id, user, include_done)


def due_tasks(db: Session = Depends(get_db), user: User = Depends(get_current_user)) -> list[CareTaskResponse]:
    """Overdue and due-in-24-hours tasks for all my pets."""
    return care_task_service.due_soon(db, user)


def create_task(
    data: CareTaskRequest, db: Session = Depends(get_db), user: User = Depends(get_current_user)
) -> CareTaskResponse:
    return care_task_service.create(db, data, user)


def update_task(
    task_id: int, data: CareTaskRequest, db: Session = Depends(get_db), user: User = Depends(get_current_user)
) -> CareTaskResponse:
    return care_task_service.update(db, task_id, data, user)


def complete_task(task_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)) -> CareTaskResponse:
    """Mark done; repeating tasks move to their next due date."""
    return care_task_service.complete(db, task_id, user)


def delete_task(task_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)) -> None:
    care_task_service.delete(db, task_id, user)
