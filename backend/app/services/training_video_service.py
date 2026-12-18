"""Training & care video library with favourites (F14). Admins manage the videos."""
import re

from sqlalchemy.orm import Session

from app.core.exceptions import BadRequestError, ResourceNotFoundError
from app.models.training_video import TrainingVideo, VideoCategory
from app.models.user import User
from app.models.video_favorite import VideoFavorite
from app.repositories import training_video_repository
from app.views.training_video import TrainingVideoRequest, TrainingVideoResponse

_YOUTUBE_PATTERNS = [
    r"youtu\.be/([A-Za-z0-9_-]{11})",
    r"youtube\.com/watch\?(?:.*&)?v=([A-Za-z0-9_-]{11})",
    r"youtube\.com/(?:embed|shorts|live)/([A-Za-z0-9_-]{11})",
]


def youtube_id(url: str) -> str:
    """Extract the 11-character video id from any common YouTube link."""
    for pattern in _YOUTUBE_PATTERNS:
        match = re.search(pattern, url)
        if match:
            return match.group(1)
    if re.fullmatch(r"[A-Za-z0-9_-]{11}", url.strip()):
        return url.strip()
    raise BadRequestError("Enter a valid YouTube link")


def search(
    db: Session, user: User, q: str | None, category: VideoCategory | None, species: str | None
) -> list[TrainingVideoResponse]:
    favorites = training_video_repository.favorite_ids(db, user.id)
    return [_to_response(v, v.id in favorites) for v in training_video_repository.search(db, q, category, species)]


def favorites(db: Session, user: User) -> list[TrainingVideoResponse]:
    return [_to_response(v, True) for v in training_video_repository.find_favorites(db, user.id)]


def add_favorite(db: Session, video_id: int, user: User) -> TrainingVideoResponse:
    video = _require(db, video_id)
    if training_video_repository.find_favorite(db, user.id, video.id) is None:
        training_video_repository.save(db, VideoFavorite(user_id=user.id, video_id=video.id))
    return _to_response(video, True)


def remove_favorite(db: Session, video_id: int, user: User) -> TrainingVideoResponse:
    video = _require(db, video_id)
    favorite = training_video_repository.find_favorite(db, user.id, video.id)
    if favorite is not None:
        training_video_repository.delete(db, favorite)
    return _to_response(video, False)


def create(db: Session, data: TrainingVideoRequest, admin: User) -> TrainingVideoResponse:
    video = TrainingVideo(created_by_id=admin.id)
    _apply(video, data)
    return _to_response(training_video_repository.save(db, video), False)


def update(db: Session, video_id: int, data: TrainingVideoRequest, admin: User) -> TrainingVideoResponse:
    video = _require(db, video_id)
    _apply(video, data)
    favorites = training_video_repository.favorite_ids(db, admin.id)
    return _to_response(training_video_repository.save(db, video), video.id in favorites)


def delete(db: Session, video_id: int) -> None:
    training_video_repository.delete(db, _require(db, video_id))


def _apply(video: TrainingVideo, data: TrainingVideoRequest) -> None:
    video.title = data.title.strip()
    video.category = data.category
    video.species = data.species
    video.description = data.description
    video.youtube_id = youtube_id(data.youtube_url)
    video.duration_minutes = data.duration_minutes


def _require(db: Session, video_id: int) -> TrainingVideo:
    video = training_video_repository.find_by_id(db, video_id)
    if video is None:
        raise ResourceNotFoundError("Video", video_id)
    return video


def _to_response(video: TrainingVideo, is_favorite: bool) -> TrainingVideoResponse:
    return TrainingVideoResponse(
        id=video.id,
        title=video.title,
        category=video.category,
        species=video.species,
        description=video.description,
        youtube_id=video.youtube_id,
        duration_minutes=video.duration_minutes,
        is_favorite=is_favorite,
        created_at=video.created_at,
    )
