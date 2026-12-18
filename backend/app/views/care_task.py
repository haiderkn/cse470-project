from datetime import datetime

from pydantic import Field

from app.models.care_task import CareTaskType, Repeat
from app.views.auth import CamelModel


class CareTaskRequest(CamelModel):
    pet_id: int
    task_type: CareTaskType
    title: str = Field(min_length=2, max_length=200)
    notes: str | None = Field(default=None, max_length=1000)
    due_at: datetime
    repeat: Repeat = Repeat.NONE
    repeat_until: datetime | None = None
    remind_in_app: bool = True
    remind_email: bool = False


class CareTaskResponse(CamelModel):
    id: int
    pet_id: int
    pet_name: str
    task_type: CareTaskType
    title: str
    notes: str | None
    due_at: datetime
    repeat: Repeat
    repeat_until: datetime | None
    remind_in_app: bool
    remind_email: bool
    active: bool
    last_completed_at: datetime | None
    prescription_id: int | None
    # OVERDUE, DUE_TODAY, UPCOMING or DONE
    state: str
