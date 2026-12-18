from fastapi import Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import get_current_user, require_roles
from app.models.role import Role
from app.models.training_video import VideoCategory
from app.models.user import User
from app.services import training_video_service
from app.views.training_video import TrainingVideoRequest, TrainingVideoResponse


def search_videos(
    q: str | None = None,
    category: VideoCategory | None = None,
    species: str | None = None,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> list[TrainingVideoResponse]:
    return training_video_service.search(db, user, q, category, species)


def my_favorites(db: Session = Depends(get_db), user: User = Depends(get_current_user)) -> list[TrainingVideoResponse]:
    return training_video_service.favorites(db, user)


def add_favorite(video_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)) -> TrainingVideoResponse:
    return training_video_service.add_favorite(db, video_id, user)


def remove_favorite(video_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)) -> TrainingVideoResponse:
    return training_video_service.remove_favorite(db, video_id, user)


def create_video(
    data: TrainingVideoRequest, db: Session = Depends(get_db), admin: User = Depends(require_roles(Role.ADMIN))
) -> TrainingVideoResponse:
    return training_video_service.create(db, data, admin)


def update_video(
    video_id: int,
    data: TrainingVideoRequest,
    db: Session = Depends(get_db),
    admin: User = Depends(require_roles(Role.ADMIN)),
) -> TrainingVideoResponse:
    return training_video_service.update(db, video_id, data, admin)


def delete_video(video_id: int, db: Session = Depends(get_db), _: User = Depends(require_roles(Role.ADMIN))) -> None:
    training_video_service.delete(db, video_id)
