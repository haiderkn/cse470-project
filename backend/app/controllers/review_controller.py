from fastapi import Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.models.review import ReviewTarget
from app.models.user import User
from app.services import review_service
from app.views.review import ReviewEligibilityResponse, ReviewListResponse, ReviewRequest, ReviewResponse


def list_reviews(
    target_type: ReviewTarget = Query(alias="targetType"),
    target_id: int = Query(alias="targetId"),
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
) -> ReviewListResponse:
    return review_service.list_for_target(db, target_type, target_id)


def check_eligibility(
    target_type: ReviewTarget = Query(alias="targetType"),
    target_id: int = Query(alias="targetId"),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> ReviewEligibilityResponse:
    """Can the logged-in user review this provider or shop?"""
    return review_service.eligibility(db, target_type, target_id, user)


def create_review(
    data: ReviewRequest, db: Session = Depends(get_db), user: User = Depends(get_current_user)
) -> ReviewResponse:
    return review_service.create(db, data, user)
