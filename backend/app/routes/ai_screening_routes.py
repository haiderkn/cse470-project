from fastapi import APIRouter, Depends, status

from app.controllers import ai_screening_controller
from app.core.dependencies import bearer_scheme
from app.routes import paths
from app.views.ai_screening import ScreeningQuestion, ScreeningResponse

router = APIRouter(
    prefix=paths.SCREENINGS, tags=["AI disease screening (F6)"], dependencies=[Depends(bearer_scheme)]
)

router.add_api_route(
    paths.SCREENING_QUESTIONS, ai_screening_controller.get_questions, methods=["GET"],
    response_model=list[ScreeningQuestion], summary="The questions to answer",
)
router.add_api_route(
    "", ai_screening_controller.create_screening, methods=["POST"],
    response_model=ScreeningResponse, status_code=status.HTTP_201_CREATED,
    summary="Screen a photo + answers (multipart form)",
)
router.add_api_route(
    "", ai_screening_controller.list_screenings, methods=["GET"],
    response_model=list[ScreeningResponse], summary="My past screenings",
)
router.add_api_route(
    paths.SCREENING_BY_ID, ai_screening_controller.get_screening, methods=["GET"],
    response_model=ScreeningResponse, summary="One screening",
)
