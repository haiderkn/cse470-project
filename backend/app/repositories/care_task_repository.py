from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.care_task import CareTask


def find_by_id(db: Session, task_id: int) -> CareTask | None:
    return db.get(CareTask, task_id)


def find_by_pet(db: Session, pet_id: int, include_done: bool = True) -> list[CareTask]:
    stmt = select(CareTask).where(CareTask.pet_id == pet_id)
    if not include_done:
        stmt = stmt.where(CareTask.active.is_(True))
    return list(db.scalars(stmt.order_by(CareTask.active.desc(), CareTask.due_at)))


def find_active_due_before(db: Session, owner_id: int, before: datetime) -> list[CareTask]:
    stmt = (
        select(CareTask)
        .where(CareTask.owner_id == owner_id, CareTask.active.is_(True), CareTask.due_at <= before)
        .order_by(CareTask.due_at)
    )
    return list(db.scalars(stmt))


def find_needing_reminder(db: Session, before: datetime) -> list[CareTask]:
    """Active tasks due before `before` (callers skip ones already reminded)."""
    stmt = select(CareTask).where(CareTask.active.is_(True), CareTask.due_at <= before)
    return list(db.scalars(stmt))


def add_all(db: Session, tasks: list[CareTask]) -> None:
    db.add_all(tasks)


def save(db: Session, task: CareTask) -> CareTask:
    db.add(task)
    db.commit()
    db.refresh(task)
    return task


def delete(db: Session, task: CareTask) -> None:
    db.delete(task)
    db.commit()
