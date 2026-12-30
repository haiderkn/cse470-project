from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.models.training_video import TrainingVideo, VideoCategory
from app.models.video_favorite import VideoFavorite


def find_by_id(db: Session, video_id: int) -> TrainingVideo | None:
    return db.get(TrainingVideo, video_id)


def search(
    db: Session, q: str | None, category: VideoCategory | None, species: str | None
) -> list[TrainingVideo]:
    stmt = select(TrainingVideo)
    if q:
        pattern = f"%{q.strip()}%"
        stmt = stmt.where(or_(TrainingVideo.title.ilike(pattern), TrainingVideo.description.ilike(pattern)))
    if category is not None:
        stmt = stmt.where(TrainingVideo.category == category)
    if species and species != "All":
        stmt = stmt.where(TrainingVideo.species.in_([species, "All"]))
    return list(db.scalars(stmt.order_by(TrainingVideo.created_at.desc())))


def favorite_ids(db: Session, user_id: int) -> set[int]:
    return set(db.scalars(select(VideoFavorite.video_id).where(VideoFavorite.user_id == user_id)))


def find_favorites(db: Session, user_id: int) -> list[TrainingVideo]:
    stmt = (
        select(TrainingVideo)
        .join(VideoFavorite, VideoFavorite.video_id == TrainingVideo.id)
        .where(VideoFavorite.user_id == user_id)
        .order_by(VideoFavorite.created_at.desc())
    )
    return list(db.scalars(stmt))


def find_favorite(db: Session, user_id: int, video_id: int) -> VideoFavorite | None:
    return db.scalar(
        select(VideoFavorite).where(VideoFavorite.user_id == user_id, VideoFavorite.video_id == video_id)
    )


def save(db: Session, entity):
    db.add(entity)
    db.commit()
    db.refresh(entity)
    return entity


def delete(db: Session, entity) -> None:
    db.delete(entity)
    db.commit()
