from fastapi import APIRouter, status

from app.controllers import policy_controller
from app.routes import paths
from app.views.policy import HelplineView, PolicyResponse

# Reading policies and the helpline is public; changing them needs an admin token.
router = APIRouter(prefix=paths.POLICIES, tags=["Policies & helpline (F18)"])

router.add_api_route(
    "", policy_controller.list_policies, methods=["GET"],
    response_model=list[PolicyResponse], summary="All policy pages",
)
router.add_api_route(
    paths.HELPLINE, policy_controller.get_helpline, methods=["GET"],
    response_model=HelplineView, summary="Helpline information",
)
router.add_api_route(
    paths.HELPLINE, policy_controller.save_helpline, methods=["PUT"],
    response_model=HelplineView, summary="Admin: edit helpline",
)
router.add_api_route(
    paths.POLICY_BY_SLUG, policy_controller.get_policy, methods=["GET"],
    response_model=PolicyResponse, summary="One policy page",
)
router.add_api_route(
    paths.POLICY_BY_SLUG, policy_controller.save_policy, methods=["PUT"],
    response_model=PolicyResponse, summary="Admin: create or edit a page",
)
router.add_api_route(
    paths.POLICY_BY_SLUG, policy_controller.delete_policy, methods=["DELETE"],
    status_code=status.HTTP_204_NO_CONTENT, summary="Admin: delete a page",
)
