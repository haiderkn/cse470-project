"""Business logic for reviews & ratings (F5).

Pet owners can review a vet/groomer only after a COMPLETED appointment, and a pet
shop only after a DELIVERED order. One review per person per provider or shop.
"""
from sqlalchemy.orm import Session

from app.core.exceptions import ConflictError, ForbiddenError, ResourceNotFoundError
from app.models.appointment import AppointmentStatus
from app.models.review import Review, ReviewTarget
from app.models.user import User
from app.repositories import appointment_repository, order_repository, provider_repository, review_repository, shop_repository
from app.services import notification_service
from app.views.review import ReviewEligibilityResponse, ReviewListResponse, ReviewRequest, ReviewResponse


def list_for_target(db: Session, target_type: ReviewTarget, target_id: int) -> ReviewListResponse:
    reviews = review_repository.find_for_target(db, target_type, target_id)
    count = len(reviews)
    average = round(sum(r.rating for r in reviews) / count, 2) if count else None
    return ReviewListResponse(
        average=average, count=count, reviews=[_to_response(r) for r in reviews]
    )


def eligibility(
    db: Session, target_type: ReviewTarget, target_id: int, user: User
) -> ReviewEligibilityResponse:
    owner_user_id = _target_owner(db, target_type, target_id)
    if owner_user_id == user.id:
        return ReviewEligibilityResponse(can_review=False, reason="You can't review yourself")
    if review_repository.find_by_author_and_target(db, user.id, target_type, target_id):
        return ReviewEligibilityResponse(can_review=False, reason="You have already reviewed this")
    if target_type == ReviewTarget.PROVIDER:
        done = appointment_repository.owner_has_appointment_with(
            db, user.id, target_id, {AppointmentStatus.COMPLETED}
        )
        reason = "You can review after a completed appointment"
    else:
        done = order_repository.has_delivered_order(db, user.id, target_id)
        reason = "You can review after an order from this shop is delivered"
    return ReviewEligibilityResponse(can_review=done, reason=None if done else reason)


def create(db: Session, data: ReviewRequest, user: User) -> ReviewResponse:
    check = eligibility(db, data.target_type, data.target_id, user)
    if not check.can_review:
        if check.reason == "You have already reviewed this":
            raise ConflictError(check.reason)
        raise ForbiddenError(check.reason or "You can't review this")
    review = review_repository.save(
        db,
        Review(
            author_id=user.id,
            target_type=data.target_type,
            target_id=data.target_id,
            rating=data.rating,
            comment=(data.comment or "").strip() or None,
        ),
    )
    owner_user_id = _target_owner(db, data.target_type, data.target_id)
    link = f"/providers/{data.target_id}" if data.target_type == ReviewTarget.PROVIDER else f"/shops/{data.target_id}"
    notification_service.notify(
        db, owner_user_id, "New review", f"{user.name} rated you {data.rating}/5.", link
    )
    return _to_response(review)


def _target_owner(db: Session, target_type: ReviewTarget, target_id: int) -> int:
    """User id of whoever is being reviewed (404 if the target doesn't exist)."""
    if target_type == ReviewTarget.PROVIDER:
        provider = provider_repository.find_by_id(db, target_id)
        if provider is None:
            raise ResourceNotFoundError("Provider", target_id)
        return provider.user_id
    shop = shop_repository.find_by_id(db, target_id)
    if shop is None:
        raise ResourceNotFoundError("Shop", target_id)
    return shop.owner_id


def _to_response(review: Review) -> ReviewResponse:
    return ReviewResponse(
        id=review.id,
        target_type=review.target_type,
        target_id=review.target_id,
        rating=review.rating,
        comment=review.comment,
        author_name=review.author.name,
        created_at=review.created_at,
    )
