from fastapi import APIRouter, Depends

from app.controllers import dashboard_controller
from app.core.dependencies import bearer_scheme
from app.routes import paths
from app.views.dashboard import DashboardResponse

router = APIRouter(prefix=paths.SHOP_DASHBOARD, tags=["Shop dashboard (F18)"], dependencies=[Depends(bearer_scheme)])

router.add_api_route(
    "", dashboard_controller.my_dashboard, methods=["GET"],
    response_model=DashboardResponse, summary="Sales, best sellers, low stock",
)
