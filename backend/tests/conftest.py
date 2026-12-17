import os
import tempfile

# Use an in-memory SQLite DB for tests so PostgreSQL is not required.
# To test against a real (EMPTY, throwaway) database instead, set TEST_DATABASE_URL.
TEST_DATABASE_URL = os.environ.get("TEST_DATABASE_URL")
os.environ["DATABASE_URL"] = TEST_DATABASE_URL or "sqlite://"
os.environ["ENABLE_BACKGROUND_JOBS"] = "false"
os.environ["GEMINI_API_KEY"] = ""
os.environ["SMTP_HOST"] = ""
os.environ["UPLOAD_DIR"] = tempfile.mkdtemp(prefix="petcare-test-uploads-")

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.pool import StaticPool

from app.core import database

if not TEST_DATABASE_URL:
    database.engine.dispose()
    database.engine = database.create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    database.SessionLocal.configure(bind=database.engine)

from app.main import app  # noqa: E402

# A tiny valid PNG for upload tests.
PNG_BYTES = bytes.fromhex(
    "89504e470d0a1a0a0000000d4948445200000001000000010806000000"
    "1f15c4890000000d49444154789c6360000002000154a24f5d0000000049454e44ae426082"
)


@pytest.fixture()
def client():
    database.Base.metadata.drop_all(database.engine)
    with TestClient(app) as c:  # runs lifespan -> init_db() + admin account
        yield c


@pytest.fixture()
def png():
    return PNG_BYTES


def register(client, email, role="USER", name=None):
    """Create an account and return auth headers."""
    r = client.post(
        "/api/auth/register",
        json={"name": name or email.split("@")[0].title(), "email": email, "password": "secret123", "role": role},
    )
    assert r.status_code == 201, r.text
    return {"Authorization": f"Bearer {r.json()['token']}"}


def admin_headers(client):
    r = client.post("/api/auth/login", json={"email": "admin@example.com", "password": "admin12345"})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['token']}"}
