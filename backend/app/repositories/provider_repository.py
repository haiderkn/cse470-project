from sqlalchemy import delete, or_, select
from sqlalchemy.orm import Session

from app.models.availability_rule import AvailabilityRule
from app.models.clinic import Clinic
from app.models.provider_profile import ProviderProfile
from app.models.role import Role
from app.models.service_package import ServicePackage, ServiceType
from app.models.user import User
from app.models.verification_status import VerificationStatus


# ---- Profiles ----
def find_by_id(db: Session, provider_id: int) -> ProviderProfile | None:
    return db.get(ProviderProfile, provider_id)


def find_by_id_for_update(db: Session, provider_id: int) -> ProviderProfile | None:
    """Lock the provider row so two bookings for the same provider can't overlap."""
    stmt = (
        select(ProviderProfile)
        .where(ProviderProfile.id == provider_id)
        .with_for_update(of=ProviderProfile)
    )
    return db.scalar(stmt.execution_options(populate_existing=True))


def find_by_user(db: Session, user_id: int) -> ProviderProfile | None:
    return db.scalar(select(ProviderProfile).where(ProviderProfile.user_id == user_id))


def search(
    db: Session,
    q: str | None = None,
    provider_type: Role | None = None,
    service: ServiceType | None = None,
    area: str | None = None,
    status: VerificationStatus | None = VerificationStatus.VERIFIED,
) -> list[ProviderProfile]:
    stmt = (
        select(ProviderProfile)
        .join(User, User.id == ProviderProfile.user_id)
        .outerjoin(Clinic, Clinic.id == ProviderProfile.clinic_id)
    )
    if status is not None:
        stmt = stmt.where(ProviderProfile.verification_status == status)
    if provider_type is not None:
        stmt = stmt.where(ProviderProfile.provider_type == provider_type)
    if q:
        pattern = f"%{q.strip()}%"
        stmt = stmt.where(
            or_(
                User.name.ilike(pattern),
                Clinic.name.ilike(pattern),
                ProviderProfile.area.ilike(pattern),
                ProviderProfile.specialization.ilike(pattern),
            )
        )
    if area:
        stmt = stmt.where(ProviderProfile.area.ilike(f"%{area.strip()}%"))
    if service is not None:
        offers = select(ServicePackage.provider_id).where(
            ServicePackage.service_type == service, ServicePackage.active.is_(True)
        )
        stmt = stmt.where(ProviderProfile.id.in_(offers))
    return list(db.scalars(stmt).unique())


def find_all(db: Session) -> list[ProviderProfile]:
    stmt = select(ProviderProfile).order_by(
        ProviderProfile.verification_status, ProviderProfile.created_at.desc()
    )
    return list(db.scalars(stmt).unique())


def save(db: Session, profile: ProviderProfile) -> ProviderProfile:
    db.add(profile)
    db.commit()
    db.refresh(profile)
    return profile


# ---- Service packages ----
def find_package(db: Session, package_id: int) -> ServicePackage | None:
    return db.get(ServicePackage, package_id)


def active_packages(db: Session, provider_id: int) -> list[ServicePackage]:
    stmt = (
        select(ServicePackage)
        .where(ServicePackage.provider_id == provider_id, ServicePackage.active.is_(True))
        .order_by(ServicePackage.price, ServicePackage.id)
    )
    return list(db.scalars(stmt))


def save_package(db: Session, package: ServicePackage) -> ServicePackage:
    db.add(package)
    db.commit()
    db.refresh(package)
    return package


# ---- Weekly availability ----
def find_rules(db: Session, provider_id: int) -> list[AvailabilityRule]:
    stmt = (
        select(AvailabilityRule)
        .where(AvailabilityRule.provider_id == provider_id)
        .order_by(AvailabilityRule.day_of_week, AvailabilityRule.start_time)
    )
    return list(db.scalars(stmt))


def replace_rules(db: Session, provider_id: int, rules: list[AvailabilityRule]) -> list[AvailabilityRule]:
    db.execute(delete(AvailabilityRule).where(AvailabilityRule.provider_id == provider_id))
    db.add_all(rules)
    db.commit()
    return find_rules(db, provider_id)
