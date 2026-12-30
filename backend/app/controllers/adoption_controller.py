from fastapi import Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.models.user import User
from app.services import adoption_service
from app.views.adoption import (
    ApplicationRequest,
    ApplicationResponse,
    DecisionRequest,
    ListingRequest,
    ListingResponse,
    MeetingRequest,
)


def search_listings(
    species: str | None = None,
    area: str | None = None,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> list[ListingResponse]:
    """Pets available for adoption from verified shelters."""
    return adoption_service.search(db, user, species, area)


def get_listing(listing_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)) -> ListingResponse:
    return adoption_service.find_one(db, listing_id, user)


def my_listings(db: Session = Depends(get_db), user: User = Depends(get_current_user)) -> list[ListingResponse]:
    return adoption_service.find_mine(db, user)


def create_listing(
    data: ListingRequest, db: Session = Depends(get_db), user: User = Depends(get_current_user)
) -> ListingResponse:
    """Verified shelters only. Upload the photo with POST /api/pets/{petId}/photo."""
    return adoption_service.create_listing(db, data, user)


def close_listing(listing_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)) -> ListingResponse:
    return adoption_service.close_listing(db, listing_id, user)


def apply(
    listing_id: int,
    data: ApplicationRequest,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> ApplicationResponse:
    return adoption_service.apply(db, listing_id, data, user)


def listing_applications(
    listing_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)
) -> list[ApplicationResponse]:
    return adoption_service.applications_for_listing(db, listing_id, user)


def my_applications(db: Session = Depends(get_db), user: User = Depends(get_current_user)) -> list[ApplicationResponse]:
    return adoption_service.my_applications(db, user)


def schedule_meeting(
    application_id: int,
    data: MeetingRequest,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> ApplicationResponse:
    return adoption_service.schedule_meeting(db, application_id, data, user)


def decide(
    application_id: int,
    data: DecisionRequest,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> ApplicationResponse:
    """Approve (transfers the pet to the adopter) or reject."""
    return adoption_service.decide(db, application_id, data, user)
