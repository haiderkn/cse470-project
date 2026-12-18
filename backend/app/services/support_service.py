"""Complaints & customer care tickets (F18): Open -> In Progress -> Resolved."""
from sqlalchemy.orm import Session

from app.core.exceptions import BadRequestError, ResourceNotFoundError
from app.models.role import Role
from app.models.support_ticket import SupportTicket, TicketStatus
from app.models.user import User
from app.repositories import support_repository, user_repository
from app.services import notification_service
from app.views.support import TicketRequest, TicketResponse, TicketStatusRequest

ALLOWED = {
    TicketStatus.OPEN: {TicketStatus.IN_PROGRESS, TicketStatus.RESOLVED},
    TicketStatus.IN_PROGRESS: {TicketStatus.RESOLVED, TicketStatus.OPEN},
    TicketStatus.RESOLVED: {TicketStatus.IN_PROGRESS},  # reopen
}


def create(db: Session, data: TicketRequest, user: User) -> TicketResponse:
    ticket = support_repository.save(
        db,
        SupportTicket(
            user_id=user.id,
            category=data.category,
            reference=data.reference,
            subject=data.subject.strip(),
            description=data.description.strip(),
        ),
    )
    for admin in user_repository.find_by_role(db, Role.ADMIN):
        notification_service.notify(
            db, admin.id, "New support ticket", f"#{ticket.id}: {ticket.subject}", "/admin/shop", commit=False
        )
    db.commit()
    return to_response(ticket)


def find_mine(db: Session, user: User) -> list[TicketResponse]:
    return [to_response(t) for t in support_repository.find_by_user(db, user.id)]


def find_one(db: Session, ticket_id: int, user: User) -> TicketResponse:
    ticket = _require(db, ticket_id)
    if ticket.user_id != user.id and user.role != Role.ADMIN:
        raise ResourceNotFoundError("Ticket", ticket_id)
    return to_response(ticket)


def find_all(db: Session, status: TicketStatus | None) -> list[TicketResponse]:
    return [to_response(t) for t in support_repository.find_all(db, status)]


def update_status(db: Session, ticket_id: int, data: TicketStatusRequest) -> TicketResponse:
    ticket = _require(db, ticket_id)
    if data.status != ticket.status and data.status not in ALLOWED[ticket.status]:
        raise BadRequestError(f"Can't move a ticket from {ticket.status.value} to {data.status.value}")
    ticket.status = data.status
    if data.admin_reply:
        ticket.admin_reply = data.admin_reply.strip()
    support_repository.save(db, ticket)
    readable = ticket.status.value.replace("_", " ").lower()
    notification_service.notify(
        db, ticket.user_id, f"Ticket #{ticket.id} is {readable}",
        ticket.admin_reply or f"Your ticket '{ticket.subject}' is now {readable}.",
        "/support", email=ticket.status == TicketStatus.RESOLVED,
    )
    return to_response(ticket)


def to_response(ticket: SupportTicket) -> TicketResponse:
    return TicketResponse(
        id=ticket.id,
        user_id=ticket.user_id,
        user_name=ticket.user.name,
        user_email=ticket.user.email,
        category=ticket.category,
        reference=ticket.reference,
        subject=ticket.subject,
        description=ticket.description,
        status=ticket.status,
        admin_reply=ticket.admin_reply,
        created_at=ticket.created_at,
        updated_at=ticket.updated_at,
    )


def _require(db: Session, ticket_id: int) -> SupportTicket:
    ticket = support_repository.find_by_id(db, ticket_id)
    if ticket is None:
        raise ResourceNotFoundError("Ticket", ticket_id)
    return ticket
