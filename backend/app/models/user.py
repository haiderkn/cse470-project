from datetime import datetime, timezone

from sqlalchemy import DateTime, Enum, Float, String
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.models.role import Role

<<<<<<< HEAD

class User(Base):
    """Application user (the `users` table). Every role uses this table."""
=======
if TYPE_CHECKING:
    from app.models.pet import Pet
    from app.models.task import Task


class User(Base):
    """Application user / pet owner (the `users` table)."""
>>>>>>> origin/main

    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(255))
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    # BCrypt hash. Never store raw passwords.
    password: Mapped[str] = mapped_column(String(255))
<<<<<<< HEAD
    role: Mapped[Role] = mapped_column(
        Enum(Role, native_enum=False, length=20), default=Role.USER
    )
    # Owner profile (F9) and location, used for nearby alerts (F12).
    phone: Mapped[str | None] = mapped_column(String(30), default=None)
    address: Mapped[str | None] = mapped_column(String(255), default=None)
    area: Mapped[str | None] = mapped_column(String(100), default=None)
    latitude: Mapped[float | None] = mapped_column(Float, default=None)
    longitude: Mapped[float | None] = mapped_column(Float, default=None)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )
=======
    role: Mapped[Role] = mapped_column(Enum(Role), default=Role.USER)
    phone: Mapped[str | None] = mapped_column(String(50), nullable=True, default=None)
    address: Mapped[str | None] = mapped_column(String(255), nullable=True, default=None)
    bio: Mapped[str | None] = mapped_column(String(1000), nullable=True, default=None)
    avatar_url: Mapped[str | None] = mapped_column(String(500), nullable=True, default=None)
    emergency_contact: Mapped[str | None] = mapped_column(String(100), nullable=True, default=None)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )

    tasks: Mapped[list["Task"]] = relationship(
        back_populates="owner", cascade="all, delete-orphan"
    )
    pets: Mapped[list["Pet"]] = relationship(
        back_populates="owner", cascade="all, delete-orphan"
    )
>>>>>>> origin/main
