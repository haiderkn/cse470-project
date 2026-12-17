"""Saving uploaded files (pet photos, chat media, product images...).

Files go to settings.upload_dir/<folder>/<random>.<ext> and are served by
main.py at /api/uploads/<folder>/<file>. The random name means URLs can't be
guessed from a pet or user id.
"""
import uuid
from pathlib import Path

from fastapi import UploadFile

from app.core.config import settings
from app.core.exceptions import BadRequestError

UPLOAD_URL_PREFIX = "/api/uploads"

IMAGE_TYPES = {"image/jpeg": ".jpg", "image/png": ".png", "image/webp": ".webp", "image/gif": ".gif"}
VIDEO_TYPES = {"video/mp4": ".mp4", "video/webm": ".webm", "video/quicktime": ".mov"}
_CHUNK = 1024 * 1024


def save_upload(file: UploadFile, folder: str, allow_video: bool = False) -> str:
    """Store the file and return its public URL path. Raises 400 if not allowed."""
    allowed = {**IMAGE_TYPES, **(VIDEO_TYPES if allow_video else {})}
    content_type = (file.content_type or "").lower()
    if content_type not in allowed:
        kinds = "an image or video" if allow_video else "an image (JPG, PNG, WEBP or GIF)"
        raise BadRequestError(f"Please upload {kinds}")

    target_dir = settings.upload_path / folder
    target_dir.mkdir(parents=True, exist_ok=True)
    name = f"{uuid.uuid4().hex}{allowed[content_type]}"
    target = target_dir / name

    limit = settings.upload_max_mb * 1024 * 1024
    size = 0
    try:
        with target.open("wb") as out:
            while chunk := file.file.read(_CHUNK):
                size += len(chunk)
                if size > limit:
                    raise BadRequestError(f"Files must be {settings.upload_max_mb} MB or smaller")
                out.write(chunk)
    except BadRequestError:
        target.unlink(missing_ok=True)
        raise
    if size == 0:
        target.unlink(missing_ok=True)
        raise BadRequestError("The uploaded file is empty")
    return f"{UPLOAD_URL_PREFIX}/{folder}/{name}"


def local_path(public_url: str) -> Path | None:
    """Map a URL returned by save_upload back to the file on disk."""
    if not public_url or not public_url.startswith(UPLOAD_URL_PREFIX + "/"):
        return None
    relative = public_url[len(UPLOAD_URL_PREFIX) + 1:]
    path = (settings.upload_path / relative).resolve()
    if settings.upload_path.resolve() not in path.parents:
        return None
    return path if path.is_file() else None
