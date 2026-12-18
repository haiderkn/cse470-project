import enum
from datetime import datetime

from sqlalchemy import DateTime, Enum, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.core.timeutils import utc_now


class VideoCategory(str, enum.Enum):
    OBEDIENCE = "OBEDIENCE"
    TOILET_TRAINING = "TOILET_TRAINING"
    FEEDING = "FEEDING"
    GROOMING = "GROOMING"
    BEHAVIOUR = "BEHAVIOUR"
    HEALTH_CARE = "HEALTH_CARE"


class TrainingVideo(Base):
    """A training or care video, hosted on YouTube (F14)."""

    __tablename__ = "training_videos"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    title: Mapped[str] = mapped_column(String(200))
    category: Mapped[VideoCategory] = mapped_column(Enum(VideoCategory, native_enum=False, length=20), index=True)
    species: Mapped[str] = mapped_column(String(20), default="All")  # Dog, Cat, Bird, All
    description: Mapped[str | None] = mapped_column(Text, default=None)
    youtube_id: Mapped[str] = mapped_column(String(20))
    duration_minutes: Mapped[int | None] = mapped_column(Integer, default=None)
    created_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), default=None)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
