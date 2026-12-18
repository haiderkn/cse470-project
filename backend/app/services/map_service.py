"""Nearby vet map & emergency finder (F11).

Uses the verified clinics from the directory (F4). "Open now" is worked out from
each clinic's weekly opening hours in local time. Emergency mode shows only
clinics that are open right now and offer emergency care or are open 24 hours.
"""
from sqlalchemy.orm import Session

from app.core.geo import distance_km
from app.core.timeutils import utc_now
from app.models.clinic import Clinic
from app.repositories import clinic_repository
from app.services import clinic_service
from app.views.map import MapClinicResponse

DAY_NAMES = ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"]


def nearby(
    db: Session,
    lat: float | None,
    lng: float | None,
    radius_km: float,
    open_now: bool,
    emergency: bool,
) -> list[MapClinicResponse]:
    now = utc_now()
    results = []
    for clinic in clinic_repository.search(db, emergency_only=emergency):
        if clinic.latitude is None or clinic.longitude is None:
            continue
        is_open = clinic_service.is_open_at(clinic, now)
        if (open_now or emergency) and not is_open:
            continue
        distance = None
        if lat is not None and lng is not None:
            distance = round(distance_km(lat, lng, clinic.latitude, clinic.longitude), 2)
            if distance > radius_km:
                continue
        results.append(
            MapClinicResponse(
                id=clinic.id,
                name=clinic.name,
                address=clinic.address,
                area=clinic.area,
                phone=clinic.phone,
                latitude=clinic.latitude,
                longitude=clinic.longitude,
                distance_km=distance,
                open_now=is_open,
                is_24_hours=clinic.is_24_hours,
                has_emergency=clinic.has_emergency,
                today_hours=_today_hours(clinic),
            )
        )
    results.sort(key=lambda r: (r.distance_km is None, r.distance_km or 0, r.name))
    return results


def _today_hours(clinic: Clinic) -> str:
    if clinic.is_24_hours:
        return "Open 24 hours"
    today = clinic_service.js_day(utc_now())
    windows = [h for h in clinic.opening_hours or [] if h.get("dayOfWeek") == today]
    if not windows:
        return f"Closed today ({DAY_NAMES[today]})"
    return ", ".join(f"{h['open']}-{h['close']}" for h in sorted(windows, key=lambda h: h["open"]))
