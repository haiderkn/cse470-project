from fastapi import Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.models.user import User
from app.services import map_service
from app.views.map import MapClinicResponse


def nearby_clinics(
    lat: float | None = Query(default=None, ge=-90, le=90),
    lng: float | None = Query(default=None, ge=-180, le=180),
    radius_km: float = Query(default=10, gt=0, le=200, alias="radiusKm"),
    open_now: bool = Query(default=False, alias="openNow"),
    emergency: bool = Query(default=False, description="Only open emergency / 24h clinics"),
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
) -> list[MapClinicResponse]:
    """Clinics on the map, nearest first when lat/lng are given."""
    return map_service.nearby(db, lat, lng, radius_km, open_now, emergency)
