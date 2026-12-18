from datetime import datetime

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.lost_found_report import LostFoundReport, ReportStatus, ReportType


def find_by_id(db: Session, report_id: int) -> LostFoundReport | None:
    return db.get(LostFoundReport, report_id)


def search(
    db: Session,
    report_type: ReportType | None,
    species: str | None,
    status: ReportStatus | None = ReportStatus.OPEN,
) -> list[LostFoundReport]:
    stmt = select(LostFoundReport)
    if status is not None:
        stmt = stmt.where(LostFoundReport.status == status)
    if report_type is not None:
        stmt = stmt.where(LostFoundReport.report_type == report_type)
    if species:
        stmt = stmt.where(func.lower(LostFoundReport.species) == species.strip().lower())
    return list(db.scalars(stmt.order_by(LostFoundReport.created_at.desc()).limit(300)))


def find_by_reporter(db: Session, reporter_id: int) -> list[LostFoundReport]:
    stmt = (
        select(LostFoundReport)
        .where(LostFoundReport.reporter_id == reporter_id)
        .order_by(LostFoundReport.created_at.desc())
    )
    return list(db.scalars(stmt))


def find_candidates(
    db: Session, opposite_type: ReportType, species: str, seen_after: datetime
) -> list[LostFoundReport]:
    """Open reports of the other type and same species, recent enough to match."""
    stmt = select(LostFoundReport).where(
        LostFoundReport.report_type == opposite_type,
        LostFoundReport.status == ReportStatus.OPEN,
        func.lower(LostFoundReport.species) == species.strip().lower(),
        LostFoundReport.seen_at >= seen_after,
    )
    return list(db.scalars(stmt))


def save(db: Session, report: LostFoundReport) -> LostFoundReport:
    db.add(report)
    db.commit()
    db.refresh(report)
    return report
