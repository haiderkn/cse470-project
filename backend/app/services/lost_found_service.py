"""Lost & found pets (F12).

Matching compares a report with open reports of the opposite type: same species,
similar colour, close by, and seen around the same time. New reports notify
matching reporters and people who live nearby.
"""
import re
from datetime import datetime, timedelta

from fastapi import UploadFile
from sqlalchemy.orm import Session

from app.core.exceptions import BadRequestError, ForbiddenError, ResourceNotFoundError
from app.core.geo import distance_km
from app.core.storage import save_upload
from app.core.timeutils import as_utc, utc_now
from app.models.lost_found_report import LostFoundReport, ReportStatus, ReportType
from app.models.user import User
from app.repositories import lost_found_repository, user_repository
from app.services import notification_service
from app.views.lost_found import LostFoundResponse, MatchResponse

MATCH_RADIUS_KM = 15.0
ALERT_RADIUS_KM = 5.0
MATCH_WINDOW_DAYS = 60
MIN_MATCH_SCORE = 30


def create(
    db: Session,
    report_type: ReportType,
    species: str,
    color: str,
    latitude: float,
    longitude: float,
    seen_at: datetime,
    photo: UploadFile,
    user: User,
    pet_name: str | None = None,
    breed: str | None = None,
    description: str | None = None,
    location_text: str | None = None,
    contact_phone: str | None = None,
) -> LostFoundResponse:
    if not (-90 <= latitude <= 90 and -180 <= longitude <= 180):
        raise BadRequestError("Pick the location on the map")
    seen = as_utc(seen_at)
    if seen > utc_now() + timedelta(hours=1):
        raise BadRequestError("The date seen can't be in the future")
    if not species.strip() or not color.strip():
        raise BadRequestError("Species and colour are required")

    report = lost_found_repository.save(
        db,
        LostFoundReport(
            reporter_id=user.id,
            report_type=report_type,
            pet_name=(pet_name or "").strip() or None,
            species=species.strip().capitalize(),
            breed=(breed or "").strip() or None,
            color=color.strip(),
            description=description,
            photo_url=save_upload(photo, "lost-found"),
            latitude=latitude,
            longitude=longitude,
            location_text=location_text,
            seen_at=seen,
            contact_phone=contact_phone or user.phone,
        ),
    )
    _send_alerts(db, report, user)
    return to_response(report, user)


def search(
    db: Session,
    user: User,
    report_type: ReportType | None,
    species: str | None,
    lat: float | None,
    lng: float | None,
    radius_km: float,
) -> list[LostFoundResponse]:
    responses = []
    for report in lost_found_repository.search(db, report_type, species):
        response = to_response(report, user)
        if lat is not None and lng is not None:
            response.distance_km = round(distance_km(lat, lng, report.latitude, report.longitude), 2)
            if response.distance_km > radius_km:
                continue
        responses.append(response)
    if lat is not None and lng is not None:
        responses.sort(key=lambda r: r.distance_km)
    return responses


def find_mine(db: Session, user: User) -> list[LostFoundResponse]:
    return [to_response(r, user) for r in lost_found_repository.find_by_reporter(db, user.id)]


def find_one(db: Session, report_id: int, user: User) -> LostFoundResponse:
    return to_response(_require(db, report_id), user)


def matches(db: Session, report_id: int, user: User) -> list[MatchResponse]:
    report = _require(db, report_id)
    if report.reporter_id != user.id:
        raise ForbiddenError("Only the person who posted this report can see its matches")
    return find_matches(db, report, user)


def resolve(db: Session, report_id: int, user: User) -> LostFoundResponse:
    report = _require(db, report_id)
    if report.reporter_id != user.id:
        raise ForbiddenError("Only the person who posted this report can close it")
    report.status = ReportStatus.RESOLVED
    return to_response(lost_found_repository.save(db, report), user)


def find_matches(db: Session, report: LostFoundReport, user: User) -> list[MatchResponse]:
    opposite = ReportType.FOUND if report.report_type == ReportType.LOST else ReportType.LOST
    seen = as_utc(report.seen_at)
    candidates = lost_found_repository.find_candidates(
        db, opposite, report.species, seen - timedelta(days=MATCH_WINDOW_DAYS)
    )
    results = []
    for other in candidates:
        if other.reporter_id == report.reporter_id:
            continue
        lost, found = (report, other) if report.report_type == ReportType.LOST else (other, report)
        # A pet can't be found long before it was lost.
        if as_utc(found.seen_at) < as_utc(lost.seen_at) - timedelta(days=1):
            continue
        score, distance = match_score(report, other)
        if score >= MIN_MATCH_SCORE:
            base = to_response(other, user).model_dump()
            base["distance_km"] = round(distance, 2)
            results.append(MatchResponse(**base, match_score=score))
    return sorted(results, key=lambda m: m.match_score, reverse=True)


def match_score(a: LostFoundReport, b: LostFoundReport) -> tuple[int, float]:
    """0-100: colour similarity (50), distance (35), breed (15)."""
    distance = distance_km(a.latitude, a.longitude, b.latitude, b.longitude)
    if distance > MATCH_RADIUS_KM:
        return 0, distance
    colours_a, colours_b = _colour_words(a.color), _colour_words(b.color)
    colour = 0.0
    if colours_a and colours_b:
        colour = len(colours_a & colours_b) / min(len(colours_a), len(colours_b))
    closeness = max(0.0, 1 - distance / MATCH_RADIUS_KM)
    breed = 1.0 if a.breed and b.breed and a.breed.strip().lower() == b.breed.strip().lower() else 0.0
    return round(colour * 50 + closeness * 35 + breed * 15), distance


def to_response(report: LostFoundReport, user: User) -> LostFoundResponse:
    return LostFoundResponse(
        id=report.id,
        report_type=report.report_type,
        pet_name=report.pet_name,
        species=report.species,
        breed=report.breed,
        color=report.color,
        description=report.description,
        photo_url=report.photo_url,
        latitude=report.latitude,
        longitude=report.longitude,
        location_text=report.location_text,
        seen_at=as_utc(report.seen_at),
        contact_phone=report.contact_phone,
        status=report.status,
        reporter_id=report.reporter_id,
        reporter_name=report.reporter.name,
        is_mine=report.reporter_id == user.id,
        created_at=report.created_at,
    )


def _send_alerts(db: Session, report: LostFoundReport, user: User) -> None:
    word = "lost" if report.report_type == ReportType.LOST else "found"
    notified = {user.id}

    for match in find_matches(db, report, user):
        if match.reporter_id in notified:
            continue
        notified.add(match.reporter_id)
        notification_service.notify(
            db, match.reporter_id, "Possible match for your report",
            f"A {report.color} {report.species.lower()} was reported {word} {match.distance_km} km from yours "
            f"(match {match.match_score}%).",
            "/lost-found", email=True, commit=False,
        )

    for neighbour in user_repository.find_with_location(db):
        if neighbour.id in notified:
            continue
        if distance_km(report.latitude, report.longitude, neighbour.latitude, neighbour.longitude) <= ALERT_RADIUS_KM:
            notified.add(neighbour.id)
            notification_service.notify(
                db, neighbour.id, f"{report.species} {word} near you",
                f"A {report.color} {report.species.lower()} was {word} near {report.location_text or 'your area'}. "
                "Keep an eye out!",
                "/lost-found", commit=False,
            )
    db.commit()


def _colour_words(text: str) -> set[str]:
    ignore = {"and", "with", "light", "dark", "mixed", "a", "the"}
    return {w for w in re.split(r"[^a-z]+", text.lower()) if w and w not in ignore}


def _require(db: Session, report_id: int) -> LostFoundReport:
    report = lost_found_repository.find_by_id(db, report_id)
    if report is None:
        raise ResourceNotFoundError("Report", report_id)
    return report
