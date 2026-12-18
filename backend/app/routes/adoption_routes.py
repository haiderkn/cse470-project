from fastapi import APIRouter, Depends, status

from app.controllers import adoption_controller
from app.core.dependencies import bearer_scheme
from app.routes import paths
from app.views.adoption import ApplicationResponse, ListingResponse

router = APIRouter(prefix=paths.ADOPTIONS, tags=["Adoption & rescue (F13)"], dependencies=[Depends(bearer_scheme)])

router.add_api_route(
    "", adoption_controller.search_listings, methods=["GET"],
    response_model=list[ListingResponse], summary="Pets available for adoption",
)
router.add_api_route(
    "", adoption_controller.create_listing, methods=["POST"],
    response_model=ListingResponse, status_code=status.HTTP_201_CREATED,
    summary="Shelter: publish a pet",
)
router.add_api_route(
    paths.ADOPTIONS_MINE, adoption_controller.my_listings, methods=["GET"],
    response_model=list[ListingResponse], summary="Shelter: my listings",
)
router.add_api_route(
    paths.ADOPTION_APPLICATIONS_ME, adoption_controller.my_applications, methods=["GET"],
    response_model=list[ApplicationResponse], summary="My adoption applications",
)
router.add_api_route(
    paths.ADOPTION_APPLICATION_MEETING, adoption_controller.schedule_meeting, methods=["PUT"],
    response_model=ApplicationResponse, summary="Shelter: schedule a meeting",
)
router.add_api_route(
    paths.ADOPTION_APPLICATION_DECISION, adoption_controller.decide, methods=["PUT"],
    response_model=ApplicationResponse, summary="Shelter: approve or reject",
)
router.add_api_route(
    paths.ADOPTION_BY_ID, adoption_controller.get_listing, methods=["GET"],
    response_model=ListingResponse, summary="One listing",
)
router.add_api_route(
    paths.ADOPTION_BY_ID, adoption_controller.close_listing, methods=["DELETE"],
    response_model=ListingResponse, summary="Shelter: close a listing",
)
router.add_api_route(
    paths.ADOPTION_APPLICATIONS, adoption_controller.apply, methods=["POST"],
    response_model=ApplicationResponse, status_code=status.HTTP_201_CREATED,
    summary="Apply to adopt",
)
router.add_api_route(
    paths.ADOPTION_APPLICATIONS, adoption_controller.listing_applications, methods=["GET"],
    response_model=list[ApplicationResponse], summary="Shelter: applications for a listing",
)
