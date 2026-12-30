from fastapi import Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import get_current_user, require_roles
from app.models.role import Role
from app.models.support_ticket import TicketStatus
from app.models.user import User
from app.services import support_service
from app.views.support import TicketRequest, TicketResponse, TicketStatusRequest


def my_tickets(db: Session = Depends(get_db), user: User = Depends(get_current_user)) -> list[TicketResponse]:
    return support_service.find_mine(db, user)


def create_ticket(data: TicketRequest, db: Session = Depends(get_db), user: User = Depends(get_current_user)) -> TicketResponse:
    return support_service.create(db, data, user)


def get_ticket(ticket_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)) -> TicketResponse:
    return support_service.find_one(db, ticket_id, user)


def all_tickets(
    status: TicketStatus | None = Query(default=None),
    db: Session = Depends(get_db),
    _: User = Depends(require_roles(Role.ADMIN)),
) -> list[TicketResponse]:
    return support_service.find_all(db, status)


def update_status(
    ticket_id: int,
    data: TicketStatusRequest,
    db: Session = Depends(get_db),
    _: User = Depends(require_roles(Role.ADMIN)),
) -> TicketResponse:
    return support_service.update_status(db, ticket_id, data)
