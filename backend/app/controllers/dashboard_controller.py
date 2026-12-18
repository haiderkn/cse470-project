from fastapi import Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.models.user import User
from app.services import dashboard_service
from app.views.dashboard import DashboardResponse


def my_dashboard(db: Session = Depends(get_db), user: User = Depends(get_current_user)) -> DashboardResponse:
    """Sales, best sellers and low-stock items for my shop."""
    return dashboard_service.for_my_shop(db, user)
