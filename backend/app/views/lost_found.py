from datetime import datetime

from app.models.lost_found_report import ReportStatus, ReportType
from app.views.auth import CamelModel


class LostFoundResponse(CamelModel):
    id: int
    report_type: ReportType
    pet_name: str | None
    species: str
    breed: str | None
    color: str
    description: str | None
    photo_url: str
    latitude: float
    longitude: float
    location_text: str | None
    seen_at: datetime
    contact_phone: str | None
    status: ReportStatus
    reporter_id: int
    reporter_name: str
    is_mine: bool
    distance_km: float | None = None
    created_at: datetime


class MatchResponse(LostFoundResponse):
    match_score: int  # 0-100
