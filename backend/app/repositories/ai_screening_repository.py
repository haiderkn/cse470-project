from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.ai_screening_report import AiScreeningReport


def find_by_id(db: Session, report_id: int) -> AiScreeningReport | None:
    return db.get(AiScreeningReport, report_id)


def find_by_owner(db: Session, owner_id: int, pet_id: int | None = None) -> list[AiScreeningReport]:
    stmt = select(AiScreeningReport).where(AiScreeningReport.owner_id == owner_id)
    if pet_id is not None:
        stmt = stmt.where(AiScreeningReport.pet_id == pet_id)
    return list(db.scalars(stmt.order_by(AiScreeningReport.created_at.desc())))


def save(db: Session, report: AiScreeningReport) -> AiScreeningReport:
    db.add(report)
    db.commit()
    db.refresh(report)
    return report
