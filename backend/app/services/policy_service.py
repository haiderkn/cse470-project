"""Policy pages (refund, terms, privacy...) and helpline info, managed by admins (F18)."""
import re

from sqlalchemy.orm import Session

from app.core.exceptions import BadRequestError, ResourceNotFoundError
from app.models.policy_page import PolicyPage
from app.repositories import policy_repository
from app.views.policy import HelplineView, PolicyRequest

HELPLINE_PREFIX = "helpline."
SLUG_PATTERN = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
RESERVED_SLUGS = {"helpline"}


def list_pages(db: Session) -> list[PolicyPage]:
    return policy_repository.find_all(db)


def get_page(db: Session, slug: str) -> PolicyPage:
    page = policy_repository.find_by_slug(db, slug)
    if page is None:
        raise ResourceNotFoundError("Policy page", slug)
    return page


def save_page(db: Session, slug: str, data: PolicyRequest) -> PolicyPage:
    slug = slug.strip().lower()
    if not SLUG_PATTERN.match(slug) or len(slug) > 80 or slug in RESERVED_SLUGS:
        raise BadRequestError("Use a short slug of lowercase letters, numbers and dashes, e.g. refund-policy")
    page = policy_repository.find_by_slug(db, slug) or PolicyPage(slug=slug)
    page.title = data.title.strip()
    page.content = data.content
    return policy_repository.save(db, page)


def delete_page(db: Session, slug: str) -> None:
    policy_repository.delete(db, get_page(db, slug))


def get_helpline(db: Session) -> HelplineView:
    values = policy_repository.get_settings(db, HELPLINE_PREFIX)
    return HelplineView(
        phone=values.get("phone", ""),
        email=values.get("email", ""),
        hours=values.get("hours", ""),
        emergency_note=values.get("emergency_note", ""),
    )


def save_helpline(db: Session, data: HelplineView) -> HelplineView:
    policy_repository.put_settings(db, HELPLINE_PREFIX, data.model_dump())
    return get_helpline(db)
