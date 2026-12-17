from fastapi import APIRouter

from app.routes import (
    adoption_routes,
    ai_screening_routes,
    appointment_routes,
    auth_routes,
    care_task_routes,
    cart_routes,
    chat_routes,
    clinic_routes,
    community_routes,
    consultation_routes,
    dashboard_routes,
    health_record_routes,
    lost_found_routes,
    map_routes,
    notification_routes,
    order_routes,
    paths,
    payment_routes,
    pet_routes,
    policy_routes,
    prescription_routes,
    product_routes,
    profile_routes,
    provider_routes,
    review_routes,
    shelter_routes,
    shop_routes,
    support_routes,
    training_video_routes,
)

api_router = APIRouter(prefix=paths.API_PREFIX)

# ---- Shared / Lead ----
api_router.include_router(auth_routes.router)
api_router.include_router(notification_routes.router)