from fastapi import APIRouter, Depends, status

from app.controllers import support_controller
from app.core.dependencies import bearer_scheme
from app.routes import paths
from app.views.support import TicketResponse

router = APIRouter(
    prefix=paths.SUPPORT_TICKETS, tags=["Complaints & support (F18)"], dependencies=[Depends(bearer_scheme)]
)

router.add_api_route(
    "", support_controller.my_tickets, methods=["GET"], response_model=list[TicketResponse], summary="My tickets"
)
router.add_api_route(
    "", support_controller.create_ticket, methods=["POST"],
    response_model=TicketResponse, status_code=status.HTTP_201_CREATED, summary="Open a ticket",
)
router.add_api_route(
    paths.SUPPORT_TICKETS_ADMIN, support_controller.all_tickets, methods=["GET"],
    response_model=list[TicketResponse], summary="Admin: all tickets",
)
router.add_api_route(
    paths.SUPPORT_TICKET_BY_ID, support_controller.get_ticket, methods=["GET"],
    response_model=TicketResponse, summary="One ticket",
)
router.add_api_route(
    paths.SUPPORT_TICKET_STATUS, support_controller.update_status, methods=["PUT"],
    response_model=TicketResponse, summary="Admin: Open -> In progress -> Resolved",
)
