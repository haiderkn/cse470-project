from fastapi import APIRouter, Depends, status

from app.controllers import care_task_controller
from app.core.dependencies import bearer_scheme
from app.routes import paths
from app.views.care_task import CareTaskResponse

router = APIRouter(
    prefix=paths.CARE_TASKS, tags=["Care plans & reminders (F8)"], dependencies=[Depends(bearer_scheme)]
)

router.add_api_route(
    "", care_task_controller.list_tasks, methods=["GET"],
    response_model=list[CareTaskResponse], summary="A pet's care plan (?petId=)",
)
router.add_api_route(
    "", care_task_controller.create_task, methods=["POST"],
    response_model=CareTaskResponse, status_code=status.HTTP_201_CREATED, summary="Add a care task",
)
router.add_api_route(
    paths.CARE_TASKS_DUE, care_task_controller.due_tasks, methods=["GET"],
    response_model=list[CareTaskResponse], summary="Overdue and due today, all my pets",
)
router.add_api_route(
    paths.CARE_TASK_BY_ID, care_task_controller.update_task, methods=["PUT"],
    response_model=CareTaskResponse, summary="Edit a care task",
)
router.add_api_route(
    paths.CARE_TASK_BY_ID, care_task_controller.delete_task, methods=["DELETE"],
    status_code=status.HTTP_204_NO_CONTENT, summary="Delete a care task",
)
router.add_api_route(
    paths.CARE_TASK_COMPLETE, care_task_controller.complete_task, methods=["POST"],
    response_model=CareTaskResponse, summary="Mark as done",
)
