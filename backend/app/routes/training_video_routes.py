from fastapi import APIRouter, Depends, status

from app.controllers import training_video_controller
from app.core.dependencies import bearer_scheme
from app.routes import paths
from app.views.training_video import TrainingVideoResponse

router = APIRouter(
    prefix=paths.TRAINING_VIDEOS, tags=["Training videos (F14)"], dependencies=[Depends(bearer_scheme)]
)

router.add_api_route(
    "", training_video_controller.search_videos, methods=["GET"],
    response_model=list[TrainingVideoResponse], summary="Search videos",
)
router.add_api_route(
    "", training_video_controller.create_video, methods=["POST"],
    response_model=TrainingVideoResponse, status_code=status.HTTP_201_CREATED, summary="Admin: add a video",
)
router.add_api_route(
    paths.TRAINING_VIDEOS_FAVORITES, training_video_controller.my_favorites, methods=["GET"],
    response_model=list[TrainingVideoResponse], summary="My saved videos",
)
router.add_api_route(
    paths.TRAINING_VIDEO_BY_ID, training_video_controller.update_video, methods=["PUT"],
    response_model=TrainingVideoResponse, summary="Admin: edit a video",
)
router.add_api_route(
    paths.TRAINING_VIDEO_BY_ID, training_video_controller.delete_video, methods=["DELETE"],
    status_code=status.HTTP_204_NO_CONTENT, summary="Admin: delete a video",
)
router.add_api_route(
    paths.TRAINING_VIDEO_FAVORITE, training_video_controller.add_favorite, methods=["POST"],
    response_model=TrainingVideoResponse, summary="Save to favourites",
)
router.add_api_route(
    paths.TRAINING_VIDEO_FAVORITE, training_video_controller.remove_favorite, methods=["DELETE"],
    response_model=TrainingVideoResponse, summary="Remove from favourites",
)