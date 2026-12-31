"""Business logic for vets/groomers: profiles, packages, weekly hours, slots (F1, F4)."""
from datetime import date, datetime, time, timedelta, timezone
from decimal import Decimal

from sqlalchemy.orm import Session

from app.core.exceptions import BadRequestError, ForbiddenError, ResourceNotFoundError
from app.core.timeutils import LOCAL_TZ, as_utc, to_local, utc_now
from app.models.availability_rule import AvailabilityRule
from app.models.provider_profile import ProviderProfile
from app.models.review import ReviewTarget
from app.models.role import PROVIDER_ROLES, Role
from app.models.service_package import ServicePackage, ServiceType
from app.models.user import User
from app.models.verification_status import VerificationStatus
from app.repositories import appointment_repository, clinic_repository, provider_repository, review_repository
from app.services import notification_service
from app.views.provider import (
    AvailabilityRuleView,
    ProviderDetailResponse,
    ProviderProfileRequest,
    ProviderSummaryResponse,
    ServicePackageRequest,
    ServicePackageResponse,
    SlotResponse,
)
from app.views.verification import VerificationRequest

SORTS = {"rating", "price_asc", "price_desc"}
MAX_SLOT_DAYS = 31


# =====================================================================
# Search & profiles (public)
# =====================================================================
def search(
    db: Session,
    q: str | None,
    provider_type: Role | None,
    service: ServiceType | None,
    area: str | None,
    sort: str,
) -> list[ProviderSummaryResponse]:
    if provider_type is not None and provider_type not in PROVIDER_ROLES:
        raise BadRequestError("type must be VET or GROOMER")
    profiles = provider_repository.search(db, q=q, provider_type=provider_type, service=service, area=area)
    summaries = _summaries(db, profiles)
    if sort == "price_asc":
        summaries.sort(key=lambda s: (s.min_price is None, s.min_price or 0))
    elif sort == "price_desc":
        summaries.sort(key=lambda s: (s.min_price is None, -(s.min_price or 0)))
    else:
        summaries.sort(key=lambda s: (s.rating is None, -(s.rating or 0), -s.review_count))
    return summaries


def find_one(db: Session, provider_id: int, user: User) -> ProviderDetailResponse:
    profile = _require(db, provider_id)
    visible = (
        profile.verification_status == VerificationStatus.VERIFIED
        or profile.user_id == user.id
        or user.role == Role.ADMIN
    )
    if not visible:
        raise ResourceNotFoundError("Provider", provider_id)
    return _detail(db, profile)


def find_all_for_admin(db: Session) -> list[ProviderSummaryResponse]:
    return _summaries(db, provider_repository.find_all(db))


def verify(db: Session, provider_id: int, data: VerificationRequest) -> ProviderDetailResponse:
    profile = _require(db, provider_id)
    profile.verification_status = data.status
    provider_repository.save(db, profile)
    message = f"Your provider profile is now {data.status.value.lower()}."
    if data.note:
        message += f" Note from admin: {data.note}"
    notification_service.notify(db, profile.user_id, "Profile verification", message, "/provider/schedule")
    return _detail(db, profile)


# =====================================================================
# The logged-in provider
# =====================================================================
def find_mine(db: Session, user: User) -> ProviderDetailResponse:
    return _detail(db, require_own_profile(db, user))


def save_mine(db: Session, data: ProviderProfileRequest, user: User) -> ProviderDetailResponse:
    if user.role not in PROVIDER_ROLES:
        raise ForbiddenError("Only vets and groomers have a provider profile")
    if data.clinic_id is not None:
        clinic = clinic_repository.find_by_id(db, data.clinic_id)
        if clinic is None:
            raise ResourceNotFoundError("Clinic", data.clinic_id)
        if clinic.verification_status != VerificationStatus.VERIFIED and clinic.owner_id != user.id:
            raise BadRequestError("You can only join a verified clinic or one you registered")

    profile = provider_repository.find_by_user(db, user.id)
    if profile is None:
        profile = ProviderProfile(user_id=user.id, provider_type=user.role)
    profile.clinic_id = data.clinic_id
    profile.specialization = data.specialization
    profile.area = data.area.strip()
    profile.phone = data.phone
    profile.bio = data.bio
    return _detail(db, provider_repository.save(db, profile))


def get_availability(db: Session, user: User) -> list[AvailabilityRuleView]:
    profile = require_own_profile(db, user)
    return [_rule_view(r) for r in provider_repository.find_rules(db, profile.id)]


def save_availability(
    db: Session, rules: list[AvailabilityRuleView], user: User
) -> list[AvailabilityRuleView]:
    profile = require_own_profile(db, user)
    by_day: dict[int, list[AvailabilityRuleView]] = {}
    for rule in rules:
        by_day.setdefault(rule.day_of_week, []).append(rule)
    for day, day_rules in by_day.items():
        day_rules.sort(key=lambda r: r.start_time)
        for earlier, later in zip(day_rules, day_rules[1:]):
            if later.start_time < earlier.end_time:
                raise BadRequestError(f"Working hours overlap on day {day}")

    models = [
        AvailabilityRule(
            provider_id=profile.id,
            day_of_week=r.day_of_week,
            start_time=time.fromisoformat(r.start_time),
            end_time=time.fromisoformat(r.end_time),
        )
        for r in rules
    ]
    return [_rule_view(r) for r in provider_repository.replace_rules(db, profile.id, models)]


def create_package(db: Session, data: ServicePackageRequest, user: User) -> ServicePackage:
    profile = require_own_profile(db, user)
    package = ServicePackage(provider_id=profile.id)
    _apply_package(package, data)
    return provider_repository.save_package(db, package)


def update_package(db: Session, package_id: int, data: ServicePackageRequest, user: User) -> ServicePackage:
    package = _require_own_package(db, package_id, user)
    _apply_package(package, data)
    return provider_repository.save_package(db, package)


def delete_package(db: Session, package_id: int, user: User) -> None:
    """Deactivate: past appointments keep pointing at it."""
    package = _require_own_package(db, package_id, user)
    package.active = False
    provider_repository.save_package(db, package)


def require_own_profile(db: Session, user: User) -> ProviderProfile:
    profile = provider_repository.find_by_user(db, user.id)
    if profile is None:
        raise ResourceNotFoundError("Provider profile for user", user.id)
    return profile


# =====================================================================
# Time slots
# =====================================================================
def get_slots(
    db: Session, provider_id: int, package_id: int, start_date: date | None, days: int
) -> list[SlotResponse]:
    profile = _require(db, provider_id)
    package = _require_active_package(db, profile, package_id)
    days = max(1, min(days, MAX_SLOT_DAYS))
    first_day = start_date or to_local(utc_now()).date()
    range_start = datetime.combine(first_day, time.min, tzinfo=LOCAL_TZ)
    range_end = range_start + timedelta(days=days)

    rules = provider_repository.find_rules(db, profile.id)
    booked = appointment_repository.find_booked_between(
        db, profile.id, range_start.astimezone(timezone.utc), range_end.astimezone(timezone.utc)
    )
    busy = [(as_utc(a.start_at), as_utc(a.end_at)) for a in booked]
    now = utc_now()

    slots: list[SlotResponse] = []
    for offset in range(days):
        day = first_day + timedelta(days=offset)
        for start, end in _day_slots(day, rules, package.duration_minutes):
            if start <= now:
                continue
            free = not any(s < end and e > start for s, e in busy)
            slots.append(SlotResponse(start=start, end=end, available=free))
    return slots


def is_valid_slot(rules: list[AvailabilityRule], duration_minutes: int, start: datetime) -> bool:
    """True if `start` is one of the slots generated from the weekly rules."""
    local_day = to_local(start).date()
    return any(s == as_utc(start) for s, _ in _day_slots(local_day, rules, duration_minutes))


def _day_slots(
    day: date, rules: list[AvailabilityRule], duration_minutes: int
) -> list[tuple[datetime, datetime]]:
    weekday = (day.weekday() + 1) % 7  # 0 = Sunday
    length = timedelta(minutes=duration_minutes)
    slots = []
    for rule in rules:
        if rule.day_of_week != weekday:
            continue
        cursor = datetime.combine(day, rule.start_time, tzinfo=LOCAL_TZ)
        window_end = datetime.combine(day, rule.end_time, tzinfo=LOCAL_TZ)
        while cursor + length <= window_end:
            slots.append((cursor.astimezone(timezone.utc), (cursor + length).astimezone(timezone.utc)))
            cursor += length
    return sorted(slots)


# =====================================================================
# Helpers
# =====================================================================
def _require(db: Session, provider_id: int) -> ProviderProfile:
    profile = provider_repository.find_by_id(db, provider_id)
    if profile is None:
        raise ResourceNotFoundError("Provider", provider_id)
    return profile


def _require_active_package(db: Session, profile: ProviderProfile, package_id: int) -> ServicePackage:
    package = provider_repository.find_package(db, package_id)
    if package is None or package.provider_id != profile.id or not package.active:
        raise ResourceNotFoundError("Service package", package_id)
    return package


def _require_own_package(db: Session, package_id: int, user: User) -> ServicePackage:
    profile = require_own_profile(db, user)
    package = provider_repository.find_package(db, package_id)
    if package is None or package.provider_id != profile.id or not package.active:
        raise ResourceNotFoundError("Service package", package_id)
    return package


def _apply_package(package: ServicePackage, data: ServicePackageRequest) -> None:
    package.name = data.name.strip()
    package.service_type = data.service_type
    package.duration_minutes = data.duration_minutes
    package.price = Decimal(str(data.price))
    package.description = data.description


def _rule_view(rule: AvailabilityRule) -> AvailabilityRuleView:
    return AvailabilityRuleView(
        day_of_week=rule.day_of_week,
        start_time=rule.start_time.strftime("%H:%M"),
        end_time=rule.end_time.strftime("%H:%M"),
    )


def _summaries(db: Session, profiles: list[ProviderProfile]) -> list[ProviderSummaryResponse]:
    stats = review_repository.rating_stats(db, ReviewTarget.PROVIDER, [p.id for p in profiles])
    return [_summary(db, p, stats.get(p.id)) for p in profiles]


def _summary(
    db: Session, profile: ProviderProfile, stat: tuple[float, int] | None
) -> ProviderSummaryResponse:
    packages = provider_repository.active_packages(db, profile.id)
    return ProviderSummaryResponse(
        id=profile.id,
        user_id=profile.user_id,
        name=profile.user.name,
        type=profile.provider_type,
        clinic_id=profile.clinic_id,
        clinic_name=profile.clinic.name if profile.clinic else None,
        area=profile.area,
        specialization=profile.specialization,
        verified=profile.verification_status == VerificationStatus.VERIFIED,
        verification_status=profile.verification_status,
        rating=stat[0] if stat else None,
        review_count=stat[1] if stat else 0,
        min_price=float(min(p.price for p in packages)) if packages else None,
        services=sorted({p.service_type for p in packages}, key=lambda s: s.value),
    )


def _detail(db: Session, profile: ProviderProfile) -> ProviderDetailResponse:
    stat = review_repository.rating_stats(db, ReviewTarget.PROVIDER, [profile.id]).get(profile.id)
    summary = _summary(db, profile, stat)
    packages = provider_repository.active_packages(db, profile.id)
    return ProviderDetailResponse(
        **summary.model_dump(),
        phone=profile.phone,
        bio=profile.bio,
        email=profile.user.email,
        packages=[ServicePackageResponse.model_validate(p) for p in packages],
        created_at=profile.created_at,
    )
