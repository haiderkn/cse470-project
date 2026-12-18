from datetime import datetime

from pydantic import Field

from app.models.training_video import VideoCategory
from app.views.auth import CamelModel


class TrainingVideoRequest(CamelModel):
    title: str = Field(min_length=3, max_length=200)
    category: VideoCategory
    species: str = Field(default="All", pattern="^(Dog|Cat|Bird|Rabbit|All)$")
    description: str | None = Field(default=None, max_length=4000)
    youtube_url: str = Field(min_length=11, max_length=300, examples=["https://www.youtube.com/watch?v=XXXXXXXXXXX"])
    duration_minutes: int | None = Field(default=None, ge=1, le=600)


class TrainingVideoResponse(CamelModel):
    id: int
    title: str
    category: VideoCategory
    species: str
    description: str | None
    youtube_id: str
    duration_minutes: int | None
    is_favorite: bool
    created_at: datetime