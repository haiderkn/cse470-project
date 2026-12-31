from datetime import datetime

from pydantic import Field

from app.models.review import ReviewTarget
from app.views.auth import CamelModel


class ReviewRequest(CamelModel):
    target_type: ReviewTarget
    target_id: int
    rating: int = Field(ge=1, le=5)
    comment: str | None = Field(default=None, max_length=2000)


class ReviewResponse(CamelModel):
    id: int
    target_type: ReviewTarget
    target_id: int
    rating: int
    comment: str | None
    author_name: str
    created_at: datetime


class ReviewListResponse(CamelModel):
    average: float | None
    count: int
    reviews: list[ReviewResponse]


class ReviewEligibilityResponse(CamelModel):
    can_review: bool
    reason: str | None
