from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.models.clinic import Clinic
from app.models.verification_status import VerificationStatus


def find_by_id(db: Session, clinic_id: int) -> Clinic | None:
    return db.get(Clinic, clinic_id)


def search(
    db: Session,
    q: str | None = None,
    area: str | None = None,
    status: VerificationStatus | None = VerificationStatus.VERIFIED,
    emergency_only: bool = False,
) -> list[Clinic]:
    stmt = select(Clinic)
    if status is not None:
        stmt = stmt.where(Clinic.verification_status == status)
    if q:
        pattern = f"%{q.strip()}%"
        stmt = stmt.where(
            or_(Clinic.name.ilike(pattern), Clinic.services.ilike(pattern), Clinic.area.ilike(pattern))
        )
    if area:
        stmt = stmt.where(Clinic.area.ilike(f"%{area.strip()}%"))
    if emergency_only:
        stmt = stmt.where(or_(Clinic.has_emergency.is_(True), Clinic.is_24_hours.is_(True)))
    return list(db.scalars(stmt.order_by(Clinic.name)))


def find_by_owner(db: Session, owner_id: int) -> list[Clinic]:
    return list(db.scalars(select(Clinic).where(Clinic.owner_id == owner_id).order_by(Clinic.name)))


def find_all(db: Session) -> list[Clinic]:
    return list(db.scalars(select(Clinic).order_by(Clinic.verification_status, Clinic.created_at.desc())))


def save(db: Session, clinic: Clinic) -> Clinic:
    db.add(clinic)
    db.commit()
    db.refresh(clinic)
    return clinic
