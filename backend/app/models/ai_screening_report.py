from datetime import datetime

from sqlalchemy import JSON, DateTime, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.core.timeutils import utc_now


class AiScreeningReport(Base):
    """Result of an AI disease screening (F6). Not a diagnosis."""

    __tablename__ = "ai_screening_reports"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    pet_id: Mapped[int] = mapped_column(ForeignKey("pets.id", ondelete="CASCADE"), index=True)
    owner_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    image_url: Mapped[str] = mapped_column(String(300))
    answers: Mapped[dict] = mapped_column(JSON, default=dict)
    # [{"name": "...", "likelihood": "high|medium|low", "description": "..."}]
    possible_conditions: Mapped[list] = mapped_column(JSON, default=list)
    next_steps: Mapped[list] = mapped_column(JSON, default=list)
    urgency: Mapped[str] = mapped_column(String(10))  # low / medium / high
    engine: Mapped[str] = mapped_column(String(50))   # gemini model name, or "rules"
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
