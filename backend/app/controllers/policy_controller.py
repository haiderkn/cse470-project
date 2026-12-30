from fastapi import Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import require_roles
from app.models.policy_page import PolicyPage
from app.models.role import Role
from app.models.user import User
from app.services import policy_service
from app.views.policy import HelplineView, PolicyRequest


def list_policies(db: Session = Depends(get_db)) -> list[PolicyPage]:
    """Public."""
    return policy_service.list_pages(db)


def get_policy(slug: str, db: Session = Depends(get_db)) -> PolicyPage:
    """Public."""
    return policy_service.get_page(db, slug)


def save_policy(
    slug: str, data: PolicyRequest, db: Session = Depends(get_db), _: User = Depends(require_roles(Role.ADMIN))
) -> PolicyPage:
    return policy_service.save_page(db, slug, data)


def delete_policy(slug: str, db: Session = Depends(get_db), _: User = Depends(require_roles(Role.ADMIN))) -> None:
    policy_service.delete_page(db, slug)


def get_helpline(db: Session = Depends(get_db)) -> HelplineView:
    """Public."""
    return policy_service.get_helpline(db)


def save_helpline(
    data: HelplineView, db: Session = Depends(get_db), _: User = Depends(require_roles(Role.ADMIN))
) -> HelplineView:
    return policy_service.save_helpline(db, data)
