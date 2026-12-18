from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.support_ticket import SupportTicket, TicketStatus


def find_by_id(db: Session, ticket_id: int) -> SupportTicket | None:
    return db.get(SupportTicket, ticket_id)


def find_by_user(db: Session, user_id: int) -> list[SupportTicket]:
    stmt = select(SupportTicket).where(SupportTicket.user_id == user_id).order_by(SupportTicket.created_at.desc())
    return list(db.scalars(stmt))


def find_all(db: Session, status: TicketStatus | None) -> list[SupportTicket]:
    stmt = select(SupportTicket)
    if status is not None:
        stmt = stmt.where(SupportTicket.status == status)
    return list(db.scalars(stmt.order_by(SupportTicket.status, SupportTicket.created_at)))


def save(db: Session, ticket: SupportTicket) -> SupportTicket:
    db.add(ticket)
    db.commit()
    db.refresh(ticket)
    return ticket
