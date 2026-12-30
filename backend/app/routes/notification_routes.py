from fastapi import APIRouter, Depends, status

from app.controllers import notification_controller
from app.core.dependencies import bearer_scheme
from app.routes import paths
from app.views.notification import NotificationResponse, UnreadCountResponse

router = APIRouter(
    prefix=paths.NOTIFICATIONS, tags=["Notifications"], dependencies=[Depends(bearer_scheme)]
)

router.add_api_route(
    "", notification_controller.list_notifications, methods=["GET"],
    response_model=list[NotificationResponse], summary="My notifications",
)
router.add_api_route(
    paths.NOTIFICATIONS_UNREAD, notification_controller.unread_count, methods=["GET"],
    response_model=UnreadCountResponse, summary="Number of unread notifications",
)
router.add_api_route(
    paths.NOTIFICATIONS_READ_ALL, notification_controller.mark_all_read, methods=["POST"],
    status_code=status.HTTP_204_NO_CONTENT, summary="Mark all as read",
)
router.add_api_route(
    paths.NOTIFICATION_READ, notification_controller.mark_read, methods=["POST"],
    response_model=NotificationResponse, summary="Mark one as read",
)
