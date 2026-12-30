"""Application settings, read from environment variables / a .env file.

Equivalent of Spring's application.properties. Import the shared `settings`
object anywhere you need a value.
"""
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_name: str = "PetCare BD API"
    # Local time zone used for opening hours, availability and reminders.
    app_timezone: str = "Asia/Dhaka"
    # Used in emails so links point at the React app.
    frontend_url: str = "http://localhost:5173"

<<<<<<< HEAD
    # ----- Database -----
    database_url: str = "postgresql+psycopg://petcare:petcare@localhost:5432/petcare_db"
=======
    # ----- Database (default SQLite for instant setup; override with PostgreSQL in .env) -----
    database_url: str = "sqlite:///./app.db"
>>>>>>> origin/main
    echo_sql: bool = False

    # ----- JWT (used by core/security.py) -----
    jwt_secret: str = "change-me-this-is-a-demo-secret-key-please-replace-32+chars"
    jwt_algorithm: str = "HS256"
    jwt_expiration_minutes: int = 60 * 24  # 24 hours

    # ----- CORS -----
    cors_allowed_origins: str = "http://localhost:5173,http://127.0.0.1:5173"

    # ----- First admin account (created on startup if missing) -----
    admin_email: str = "admin@example.com"
    admin_password: str = "admin12345"
    admin_name: str = "System Admin"

    # ----- File uploads (photos, videos, chat media) -----
    upload_dir: str = str(BACKEND_DIR / "uploads")
    upload_max_mb: int = 20

    # ----- Email (care reminders, notifications). Empty host = log only -----
    smtp_host: str = ""
    smtp_port: int = 587
    smtp_user: str = ""
    smtp_password: str = ""
    smtp_from: str = "PetCare BD <no-reply@example.com>"
    smtp_use_tls: bool = True

    # ----- AI disease screening (Google Gemini API, free tier) -----
    gemini_api_key: str = ""
    gemini_model: str = "gemini-3.5-flash-lite"

    # ----- Video consultation (optional TURN relay, e.g. Metered) -----
    turn_username: str = ""
    turn_password: str = ""
    consultation_join_early_minutes: int = 15
    consultation_join_late_minutes: int = 60

    # ----- Shop -----
    order_reservation_minutes: int = 15
    low_stock_threshold: int = 5

    # ----- Background jobs (reminders, expiring unpaid orders) -----
    enable_background_jobs: bool = True
    job_interval_seconds: int = 60

    @property
    def cors_origins(self) -> list[str]:
        return [o.strip() for o in self.cors_allowed_origins.split(",") if o.strip()]

    @property
    def upload_path(self) -> Path:
        return Path(self.upload_dir)


settings = Settings()
