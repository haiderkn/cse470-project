from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Integer, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.core.timeutils import utc_now


class CommunityVote(Base):
    """One user's upvote or report on a question or answer (F15).

    kind = "UPVOTE" | "REPORT"; target_type = "QUESTION" | "ANSWER".
    The unique constraint stops double-voting and double-reporting.
    """

    __tablename__ = "community_votes"
    __table_args__ = (
        UniqueConstraint("user_id", "kind", "target_type", "target_id", name="uq_community_vote"),
    )

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    kind: Mapped[str] = mapped_column(String(10))
    target_type: Mapped[str] = mapped_column(String(10))
    target_id: Mapped[int] = mapped_column(Integer, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
