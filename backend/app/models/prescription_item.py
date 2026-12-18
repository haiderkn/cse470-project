from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base

if TYPE_CHECKING:
    from app.models.prescription import Prescription


class PrescriptionItem(Base):
    """One medicine on a prescription: what, how much, how often, how long."""

    __tablename__ = "prescription_items"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    prescription_id: Mapped[int] = mapped_column(
        ForeignKey("prescriptions.id", ondelete="CASCADE"), index=True
    )
    medication: Mapped[str] = mapped_column(String(150))
    dosage: Mapped[str] = mapped_column(String(100))            # e.g. "5 ml", "1 tablet"
    times_per_day: Mapped[int] = mapped_column(Integer)         # 1-4
    duration_days: Mapped[int] = mapped_column(Integer)
    notes: Mapped[str | None] = mapped_column(String(300), default=None)

    prescription: Mapped["Prescription"] = relationship(back_populates="items")
