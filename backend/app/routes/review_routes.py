from fastapi import APIRouter, Depends, status

from app.controllers import review_controller
from app.core.dependencies import bearer_scheme
from app.routes import paths
from app.views.review import ReviewEligibilityResponse, ReviewListResponse, ReviewResponse

router = APIRouter(prefix=paths.REVIEWS, tags=["Reviews (F5)"], dependencies=[Depends(bearer_scheme)])

router.add_api_route(
    "", review_controller.list_reviews, methods=["GET"],
    response_model=ReviewListResponse, summary="Reviews of a provider or shop",
)
router.add_api_route(
    "", review_controller.create_review, methods=["POST"],
    response_model=ReviewResponse, status_code=status.HTTP_201_CREATED,
    summary="Write a review (after a completed visit / delivered order)",
)
router.add_api_route(
    paths.REVIEWS_ELIGIBILITY, review_controller.check_eligibility, methods=["GET"],
    response_model=ReviewEligibilityResponse, summary="Can I review this?",
)
