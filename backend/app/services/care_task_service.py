"""Business logic for care plans and reminders (F8).

- Repeating tasks move their due date forward when completed.
- Each occurrence gets one reminder (in-app and/or email) when it comes due.
- Tasks whose due time has passed are reported as OVERDUE.
"""
import calendar
import logging
from datetime import datetime, timedelta

from sqlalchemy.orm import Session

from app.core.exceptions import BadRequestError, ResourceNotFoundError
from app.core.timeutils import as_utc, to_local, utc_now
from app.models.care_task import CareTask, CareTaskType, Repeat
from app.models.prescription import Prescription
from app.models.user import User
from app.repositories import care_task_repository, pet_repository
from app.services import notification_service, pet_service
from app.views.care_task import CareTaskRequest, CareTaskResponse

logger = logging.getLogger("app.care")

# How long before the due time a reminder goes out.
REMINDER_LEAD = {
    CareTaskType.MEDICATION: timedelta(minutes=0),
    CareTaskType.VACCINATION: timedelta(days=1),
    CareTaskType.CHECKUP: timedelta(days=1),
    CareTaskType.GROOMING: timedelta(hours=12),
    CareTaskType.OTHER: timedelta(hours=2),
}
MEDICATION_TIMES = {1: ["08:00"], 2: ["08:00", "20:00"], 3: ["08:00", "14:00", "20:00"], 4: ["08:00", "12:00", "16:00", "20:00"]}


def list_for_pet(db: Session, pet_id: int, user: User, include_done: bool) -> list[CareTaskResponse]:
    pet = pet_service.require_viewable(db, pet_id, user)
    return [to_response(t, pet.name) for t in care_task_repository.find_by_pet(db, pet_id, include_done)]


def due_soon(db: Session, user: User) -> list[CareTaskResponse]:
    """Everything overdue or due in the next 24 hours, across all my pets."""
    tasks = care_task_repository.find_active_due_before(db, user.id, utc_now() + timedelta(days=1))
    names = {p.id: p.name for p in pet_repository.find_by_owner(db, user.id)}
    return [to_response(t, names.get(t.pet_id, "")) for t in tasks]


def create(db: Session, data: CareTaskRequest, user: User) -> CareTaskResponse:
    pet = pet_service.require_owned(db, data.pet_id, user)
    task = CareTask(pet_id=pet.id, owner_id=user.id)
    _apply(task, data)
    return to_response(care_task_repository.save(db, task), pet.name)


def update(db: Session, task_id: int, data: CareTaskRequest, user: User) -> CareTaskResponse:
    task = _require_own(db, task_id, user)
    if data.pet_id != task.pet_id:
        pet_service.require_owned(db, data.pet_id, user)
    _apply(task, data)
    task.active = True
    task.reminded_for = None
    task = care_task_repository.save(db, task)
    return to_response(task, pet_repository.find_by_id(db, task.pet_id).name)


def delete(db: Session, task_id: int, user: User) -> None:
    care_task_repository.delete(db, _require_own(db, task_id, user))


def complete(db: Session, task_id: int, user: User) -> CareTaskResponse:
    task = _require_own(db, task_id, user)
    if not task.active:
        raise BadRequestError("This task is already done")
    now = utc_now()
    task.last_completed_at = now
    next_due = next_occurrence(as_utc(task.due_at), task.repeat)
    # Skip occurrences that were missed while the task sat overdue.
    while next_due is not None and next_due <= now:
        next_due = next_occurrence(next_due, task.repeat)
    until = as_utc(task.repeat_until)
    if next_due is None or (until is not None and next_due > until):
        task.active = False
    else:
        task.due_at = next_due
        task.reminded_for = None
    task = care_task_repository.save(db, task)
    return to_response(task, pet_repository.find_by_id(db, task.pet_id).name)


def create_medication_tasks(db: Session, prescription: Prescription, owner_id: int) -> list[CareTask]:
    """One daily reminder per dose time for the length of each medicine (F7 -> F8).

    Added to the session only; the prescription service commits.
    """
    tasks = []
    start_day = to_local(utc_now()).date()
    for item in prescription.items:
        last_day = start_day + timedelta(days=item.duration_days - 1)
        for hhmm in MEDICATION_TIMES[item.times_per_day]:
            hour, minute = map(int, hhmm.split(":"))
            first = to_local(utc_now()).replace(hour=hour, minute=minute, second=0, microsecond=0)
            if first <= to_local(utc_now()):
                first += timedelta(days=1)
            end = to_local(utc_now()).replace(
                year=last_day.year, month=last_day.month, day=last_day.day,
                hour=hour, minute=minute, second=0, microsecond=0,
            )
            if first > end:
                continue
            tasks.append(
                CareTask(
                    pet_id=prescription.pet_id,
                    owner_id=owner_id,
                    task_type=CareTaskType.MEDICATION,
                    title=f"{item.medication}: {item.dosage}",
                    notes=item.notes or prescription.instructions,
                    due_at=as_utc(first),
                    repeat=Repeat.DAILY,
                    repeat_until=as_utc(end),
                    remind_in_app=True,
                    remind_email=False,
                    prescription_id=prescription.id,
                )
            )
    care_task_repository.add_all(db, tasks)
    return tasks


def send_due_reminders(db: Session) -> int:
    """Background job (runs every minute): send each due occurrence's reminder once."""
    now = utc_now()
    longest_lead = max(REMINDER_LEAD.values())
    sent = 0
    for task in care_task_repository.find_needing_reminder(db, now + longest_lead):
        due = as_utc(task.due_at)
        if as_utc(task.reminded_for) == due:
            continue
        if due - REMINDER_LEAD[task.task_type] > now:
            continue
        pet = pet_repository.find_by_id(db, task.pet_id)
        pet_name = pet.name if pet else "your pet"
        overdue = due < now
        title = f"{'Overdue' if overdue else 'Reminder'}: {task.title}"
        body = f"{pet_name}: {task.title} {'was due' if overdue else 'is due'} {to_local(due).strftime('%a %d %b, %I:%M %p')}."
        if task.remind_in_app or task.remind_email:
            notification_service.notify(
                db, task.owner_id, title, body, f"/pets/{task.pet_id}",
                email=task.remind_email, commit=False,
            )
        task.reminded_for = due
        db.add(task)
        sent += 1
    db.commit()
    if sent:
        logger.info("Sent %d care reminder(s)", sent)
    return sent


def next_occurrence(due: datetime, repeat: Repeat) -> datetime | None:
    """Next due time, keeping the same local clock time (e.g. 08:00 every day)."""
    if repeat == Repeat.NONE:
        return None
    local = to_local(due)
    if repeat == Repeat.DAILY:
        nxt = local + timedelta(days=1)
    elif repeat == Repeat.WEEKLY:
        nxt = local + timedelta(weeks=1)
    elif repeat == Repeat.MONTHLY:
        nxt = _add_months(local, 1)
    else:
        nxt = _add_months(local, 12)
    return as_utc(nxt)


def state_of(task: CareTask, now: datetime | None = None) -> str:
    if not task.active:
        return "DONE"
    now = now or utc_now()
    due = as_utc(task.due_at)
    if due < now:
        return "OVERDUE"
    if to_local(due).date() == to_local(now).date():
        return "DUE_TODAY"
    return "UPCOMING"


def to_response(task: CareTask, pet_name: str) -> CareTaskResponse:
    return CareTaskResponse(
        id=task.id,
        pet_id=task.pet_id,
        pet_name=pet_name,
        task_type=task.task_type,
        title=task.title,
        notes=task.notes,
        due_at=as_utc(task.due_at),
        repeat=task.repeat,
        repeat_until=as_utc(task.repeat_until),
        remind_in_app=task.remind_in_app,
        remind_email=task.remind_email,
        active=task.active,
        last_completed_at=as_utc(task.last_completed_at),
        prescription_id=task.prescription_id,
        state=state_of(task),
    )


def _add_months(moment: datetime, months: int) -> datetime:
    month_index = moment.month - 1 + months
    year = moment.year + month_index // 12
    month = month_index % 12 + 1
    day = min(moment.day, calendar.monthrange(year, month)[1])
    return moment.replace(year=year, month=month, day=day)


def _apply(task: CareTask, data: CareTaskRequest) -> None:
    due = as_utc(data.due_at)
    until = as_utc(data.repeat_until)
    if until is not None and until < due:
        raise BadRequestError("'Repeat until' must be after the first due date")
    task.pet_id = data.pet_id
    task.task_type = data.task_type
    task.title = data.title.strip()
    task.notes = data.notes
    task.due_at = due
    task.repeat = data.repeat
    task.repeat_until = until if data.repeat != Repeat.NONE else None
    task.remind_in_app = data.remind_in_app
    task.remind_email = data.remind_email


def _require_own(db: Session, task_id: int, user: User) -> CareTask:
    task = care_task_repository.find_by_id(db, task_id)
    if task is None or task.owner_id != user.id:
        raise ResourceNotFoundError("Care task", task_id)
    return task
