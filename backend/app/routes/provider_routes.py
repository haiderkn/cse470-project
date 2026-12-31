from fastapi import APIRouter, Depends, status

from app.controllers import provider_controller
from app.core.dependencies import bearer_scheme
from app.routes import paths
from app.views.appointment import AppointmentResponse
from app.views.provider import (
    AvailabilityRuleView,
    ProviderDetailResponse,
    ProviderSummaryResponse,
    ServicePackageResponse,
    SlotResponse,
)

router = APIRouter(
    prefix=paths.PROVIDERS, tags=["Vets & groomers (F1, F4)"], dependencies=[Depends(bearer_scheme)]
)

router.add_api_route(
    "", provider_controller.search_providers, methods=["GET"],
    response_model=list[ProviderSummaryResponse], summary="Search and compare providers",
)
# ---- the logged-in provider (declared before /{provider_id}) ----
router.add_api_route(
    paths.PROVIDERS_ME, provider_controller.my_profile, methods=["GET"],
    response_model=ProviderDetailResponse, summary="My provider profile",
)
router.add_api_route(
    paths.PROVIDERS_ME, provider_controller.save_my_profile, methods=["PUT"],
    response_model=ProviderDetailResponse, summary="Create or update my provider profile",
)
router.add_api_route(
    paths.PROVIDERS_ME_AVAILABILITY, provider_controller.my_availability, methods=["GET"],
    response_model=list[AvailabilityRuleView], summary="My weekly hours",
)
router.add_api_route(
    paths.PROVIDERS_ME_AVAILABILITY, provider_controller.save_my_availability, methods=["PUT"],
    response_model=list[AvailabilityRuleView], summary="Replace my weekly hours",
)
router.add_api_route(
    paths.PROVIDERS_ME_PACKAGES, provider_controller.create_package, methods=["POST"],
    response_model=ServicePackageResponse, status_code=status.HTTP_201_CREATED,
    summary="Add a service package",
)
router.add_api_route(
    paths.PROVIDERS_ME_PACKAGE_BY_ID, provider_controller.update_package, methods=["PUT"],
    response_model=ServicePackageResponse, summary="Edit a service package",
)
router.add_api_route(
    paths.PROVIDERS_ME_PACKAGE_BY_ID, provider_controller.delete_package, methods=["DELETE"],
    status_code=status.HTTP_204_NO_CONTENT, summary="Remove a service package",
)
router.add_api_route(
    paths.PROVIDERS_ME_APPOINTMENTS, provider_controller.my_practice_appointments, methods=["GET"],
    response_model=list[AppointmentResponse], summary="Bookings made with me",
)
router.add_api_route(
    paths.PROVIDERS_ADMIN, provider_controller.all_providers_admin, methods=["GET"],
    response_model=list[ProviderSummaryResponse], summary="Admin: all providers",
)
# ---- one provider ----
router.add_api_route(
    paths.PROVIDER_BY_ID, provider_controller.get_provider, methods=["GET"],
    response_model=ProviderDetailResponse, summary="Provider profile with packages",
)
router.add_api_route(
    paths.PROVIDER_SLOTS, provider_controller.get_slots, methods=["GET"],
    response_model=list[SlotResponse], summary="Free and booked time slots",
)
router.add_api_route(
    paths.PROVIDER_VERIFY, provider_controller.verify_provider, methods=["PUT"],
    response_model=ProviderDetailResponse, summary="Admin: verify or reject a provider",
)
