from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.review import Review, ReviewTarget


def find_for_target(db: Session, target_type: ReviewTarget, target_id: int) -> list[Review]:
    stmt = (
        select(Review)
        .where(Review.target_type == target_type, Review.target_id == target_id)
        .order_by(Review.created_at.desc())
    )
    return list(db.scalars(stmt))


def find_by_author_and_target(
    db: Session, author_id: int, target_type: ReviewTarget, target_id: int
) -> Review | None:
    return db.scalar(
        select(Review).where(
            Review.author_id == author_id,
            Review.target_type == target_type,
            Review.target_id == target_id,
        )
    )


def rating_stats(
    db: Session, target_type: ReviewTarget, target_ids: list[int]
) -> dict[int, tuple[float, int]]:
    """{target_id: (average rating, number of reviews)} for many targets at once."""
    if not target_ids:
        return {}
    stmt = (
        select(Review.target_id, func.avg(Review.rating), func.count(Review.id))
        .where(Review.target_type == target_type, Review.target_id.in_(target_ids))
        .group_by(Review.target_id)
    )
    return {target_id: (round(float(avg), 2), count) for target_id, avg, count in db.execute(stmt)}


def save(db: Session, review: Review) -> Review:
    db.add(review)
    db.commit()
    db.refresh(review)
    return review
