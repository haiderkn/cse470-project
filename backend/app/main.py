"""Entry point. Run with:  uvicorn app.main:app --reload"""
import asyncio
import logging
from contextlib import asynccontextmanager, suppress

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.core.config import settings
from app.core.database import SessionLocal, init_db
from app.core.exceptions import register_exception_handlers
from app.routes import api_router, paths
from app.services import auth_service, care_task_service, order_service

logging.basicConfig(level=logging.INFO, format="%(levelname)s:  %(name)s  %(message)s")
logger = logging.getLogger("app")

# Jobs that run every JOB_INTERVAL_SECONDS: each takes a DB session.
BACKGROUND_JOBS = [
    care_task_service.send_due_reminders,   # Maruf: care plan reminders (F8)
    order_service.expire_unpaid_orders,     # Nazmus: release reserved stock (F16)
]


async def _run_background_jobs() -> None:
    while True:
        for job in BACKGROUND_JOBS:
            db = SessionLocal()
            try:
                await asyncio.to_thread(job, db)
            except Exception:
                logger.exception("Background job %s failed", job.__name__)
            finally:
                db.close()
        await asyncio.sleep(settings.job_interval_seconds)


@asynccontextmanager
async def lifespan(_: FastAPI):
    init_db()  # create tables on startup
    db = SessionLocal()
    try:
        auth_service.ensure_admin(db)
    finally:
        db.close()

    jobs = asyncio.create_task(_run_background_jobs()) if settings.enable_background_jobs else None
    yield
    if jobs:
        jobs.cancel()
        with suppress(asyncio.CancelledError):
            await jobs


app = FastAPI(
    title=settings.app_name,
    version="0.1.0",
    description=(
        "PetCare BD: vet consultation, pet health, community & rescue and pet shop "
        "marketplace. Log in with POST /api/auth/login, then click **Authorize**."
    ),
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_methods=["*"],
    allow_headers=["*"],
)

register_exception_handlers(app)
app.include_router(api_router)

# Uploaded photos / videos, e.g. /api/uploads/pets/<file>.jpg
settings.upload_path.mkdir(parents=True, exist_ok=True)
app.mount(
    paths.API_PREFIX + paths.UPLOADS,
    StaticFiles(directory=settings.upload_path),
    name="uploads",
)


@app.get("/health", tags=["Health"])
def health() -> dict[str, str]:
    return {"status": "ok"}
