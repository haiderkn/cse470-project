from datetime import datetime

from fastapi import Depends, File, Form, Query, UploadFile
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.models.lost_found_report import ReportType
from app.models.user import User
from app.services import lost_found_service
from app.views.lost_found import LostFoundResponse, MatchResponse


def search_reports(
    type: ReportType | None = Query(default=None, description="LOST or FOUND"),
    species: str | None = None,
    lat: float | None = Query(default=None, ge=-90, le=90),
    lng: float | None = Query(default=None, ge=-180, le=180),
    radius_km: float = Query(default=25, gt=0, le=500, alias="radiusKm"),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> list[LostFoundResponse]:
    """Open reports, optionally only within radiusKm of a point."""
    return lost_found_service.search(db, user, type, species, lat, lng, radius_km)


def create_report(
    report_type: ReportType = Form(alias="reportType"),
    species: str = Form(),
    color: str = Form(),
    latitude: float = Form(),
    longitude: float = Form(),
    seen_at: datetime = Form(alias="seenAt"),
    photo: UploadFile = File(...),
    pet_name: str | None = Form(default=None, alias="petName"),
    breed: str | None = Form(default=None),
    description: str | None = Form(default=None),
    location_text: str | None = Form(default=None, alias="locationText"),
    contact_phone: str | None = Form(default=None, alias="contactPhone"),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> LostFoundResponse:
    """Report a lost or found pet (multipart form with a photo)."""
    return lost_found_service.create(
        db, report_type, species, color, latitude, longitude, seen_at, photo, user,
        pet_name=pet_name, breed=breed, description=description,
        location_text=location_text, contact_phone=contact_phone,
    )


def my_reports(db: Session = Depends(get_db), user: User = Depends(get_current_user)) -> list[LostFoundResponse]:
    return lost_found_service.find_mine(db, user)


def get_report(report_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)) -> LostFoundResponse:
    return lost_found_service.find_one(db, report_id, user)


def get_matches(report_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)) -> list[MatchResponse]:
    return lost_found_service.matches(db, report_id, user)


def resolve_report(report_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)) -> LostFoundResponse:
    return lost_found_service.resolve(db, report_id, user)
