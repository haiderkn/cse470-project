from fastapi import APIRouter, Depends, status

from app.controllers import lost_found_controller
from app.core.dependencies import bearer_scheme
from app.routes import paths
from app.views.lost_found import LostFoundResponse, MatchResponse

router = APIRouter(prefix=paths.LOST_FOUND, tags=["Lost & found (F12)"], dependencies=[Depends(bearer_scheme)])

router.add_api_route(
    "", lost_found_controller.search_reports, methods=["GET"],
    response_model=list[LostFoundResponse], summary="Open lost/found reports",
)
router.add_api_route(
    "", lost_found_controller.create_report, methods=["POST"],
    response_model=LostFoundResponse, status_code=status.HTTP_201_CREATED,
    summary="Report a lost or found pet (multipart form)",
)
router.add_api_route(
    paths.LOST_FOUND_MINE, lost_found_controller.my_reports, methods=["GET"],
    response_model=list[LostFoundResponse], summary="My reports",
)
router.add_api_route(
    paths.LOST_FOUND_BY_ID, lost_found_controller.get_report, methods=["GET"],
    response_model=LostFoundResponse, summary="One report",
)
router.add_api_route(
    paths.LOST_FOUND_MATCHES, lost_found_controller.get_matches, methods=["GET"],
    response_model=list[MatchResponse], summary="Possible matches for my report",
)
router.add_api_route(
    paths.LOST_FOUND_RESOLVE, lost_found_controller.resolve_report, methods=["POST"],
    response_model=LostFoundResponse, summary="Mark my report as resolved",
)
