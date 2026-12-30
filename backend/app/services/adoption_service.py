"""Adoption & rescue applications (F13).

Verified shelters publish pets; people apply; the shelter schedules a meeting
and approves or rejects. Approval transfers the pet's profile to the adopter
and closes the other applications.
"""
from sqlalchemy.orm import Session

from app.core.exceptions import BadRequestError, ConflictError, ForbiddenError, ResourceNotFoundError
from app.core.timeutils import as_utc, to_local, utc_now
from app.models.adoption_application import AdoptionApplication, ApplicationStatus
from app.models.adoption_listing import AdoptionListing, ListingStatus
from app.models.pet import Pet
from app.models.user import User
from app.models.verification_status import VerificationStatus
from app.repositories import adoption_repository, pet_repository
from app.services import notification_service, pet_service, shelter_service
from app.views.adoption import (
    ApplicationRequest,
    ApplicationResponse,
    DecisionRequest,
    ListingRequest,
    ListingResponse,
    MeetingRequest,
)

OPEN_STATUSES = {ApplicationStatus.SUBMITTED, ApplicationStatus.MEETING_SCHEDULED}


# ---- Listings ----
def search(db: Session, user: User, species: str | None, area: str | None) -> list[ListingResponse]:
    return _listing_responses(db, adoption_repository.search_listings(db, species, area), user)


def find_one(db: Session, listing_id: int, user: User) -> ListingResponse:
    listing = _require_listing(db, listing_id)
    is_owner = listing.shelter.user_id == user.id
    if listing.shelter.verification_status != VerificationStatus.VERIFIED and not is_owner:
        raise ResourceNotFoundError("Listing", listing_id)
    return _listing_responses(db, [listing], user)[0]


def find_mine(db: Session, user: User) -> list[ListingResponse]:
    shelter = shelter_service.require_own(db, user)
    return _listing_responses(db, adoption_repository.find_listings_by_shelter(db, shelter.id), user)


def create_listing(db: Session, data: ListingRequest, user: User) -> ListingResponse:
    shelter = shelter_service.require_verified_own(db, user)
    pet = pet_repository.save(
        db,
        Pet(
            owner_id=user.id,
            name=data.pet_name.strip(),
            species=data.species.strip().capitalize(),
            breed=data.breed,
            sex=data.sex,
            birth_date=data.birth_date,
            color=data.color,
            care_notes=data.description,
        ),
    )
    listing = adoption_repository.save_listing(
        db, AdoptionListing(shelter_id=shelter.id, pet_id=pet.id, description=data.description)
    )
    return _listing_responses(db, [listing], user)[0]


def close_listing(db: Session, listing_id: int, user: User) -> ListingResponse:
    listing = _require_own_listing(db, listing_id, user)
    if listing.status == ListingStatus.ADOPTED:
        raise BadRequestError("This pet has already been adopted")
    listing.status = ListingStatus.CLOSED
    adoption_repository.save_listing(db, listing)
    return _listing_responses(db, [listing], user)[0]


# ---- Applications ----
def apply(db: Session, listing_id: int, data: ApplicationRequest, user: User) -> ApplicationResponse:
    listing = _require_listing(db, listing_id)
    if listing.shelter.user_id == user.id:
        raise BadRequestError("You can't apply for your own shelter's pet")
    if listing.status != ListingStatus.AVAILABLE or listing.shelter.verification_status != VerificationStatus.VERIFIED:
        raise BadRequestError("This pet is not available for adoption")
    if adoption_repository.find_application_by(db, listing.id, user.id):
        raise ConflictError("You have already applied for this pet")
    application = adoption_repository.save_application(
        db,
        AdoptionApplication(
            listing_id=listing.id,
            applicant_id=user.id,
            phone=data.phone,
            housing_details=data.housing_details,
            experience=data.experience,
            other_pets=data.other_pets,
        ),
    )
    notification_service.notify(
        db, listing.shelter.user_id, "New adoption application",
        f"{user.name} applied to adopt {listing.pet.name}.", "/shelter", email=True,
    )
    return to_application_response(application)


def applications_for_listing(db: Session, listing_id: int, user: User) -> list[ApplicationResponse]:
    listing = _require_own_listing(db, listing_id, user)
    return [to_application_response(a) for a in adoption_repository.find_applications_for_listing(db, listing.id)]


def my_applications(db: Session, user: User) -> list[ApplicationResponse]:
    return [to_application_response(a) for a in adoption_repository.find_applications_by_applicant(db, user.id)]


def schedule_meeting(db: Session, application_id: int, data: MeetingRequest, user: User) -> ApplicationResponse:
    application = _require_own_application(db, application_id, user)
    if application.status not in OPEN_STATUSES:
        raise BadRequestError("This application is already decided")
    meeting = as_utc(data.meeting_at)
    if meeting <= utc_now():
        raise BadRequestError("Pick a meeting time in the future")
    application.status = ApplicationStatus.MEETING_SCHEDULED
    application.meeting_at = meeting
    application.shelter_note = data.note
    adoption_repository.save_application(db, application)
    notification_service.notify(
        db, application.applicant_id, "Adoption meeting scheduled",
        f"{application.listing.shelter.name} invited you to meet {application.listing.pet.name} on "
        f"{to_local(meeting).strftime('%a %d %b, %I:%M %p')} at {application.listing.shelter.address}.",
        "/adoption", email=True,
    )
    return to_application_response(application)


def decide(db: Session, application_id: int, data: DecisionRequest, user: User) -> ApplicationResponse:
    application = _require_own_application(db, application_id, user)
    listing = application.listing
    if application.status not in OPEN_STATUSES:
        raise BadRequestError("This application is already decided")
    if data.approve and listing.status != ListingStatus.AVAILABLE:
        raise BadRequestError("This pet is no longer available")

    now = utc_now()
    application.status = ApplicationStatus.APPROVED if data.approve else ApplicationStatus.REJECTED
    application.shelter_note = data.note or application.shelter_note
    application.decided_at = now
    db.add(application)

    if data.approve:
        # Transfer the pet's profile to the adopter (F9) and close the listing.
        pet_service.transfer_ownership(db, listing.pet, application.applicant_id)
        listing.status = ListingStatus.ADOPTED
        db.add(listing)
        for other in adoption_repository.find_applications_for_listing(db, listing.id):
            if other.id != application.id and other.status in OPEN_STATUSES:
                other.status = ApplicationStatus.REJECTED
                other.shelter_note = "Another applicant adopted this pet."
                other.decided_at = now
                db.add(other)
                notification_service.notify(
                    db, other.applicant_id, "Adoption update",
                    f"{listing.pet.name} has been adopted by another family. Thank you for applying.",
                    "/adoption", commit=False,
                )
    db.commit()
    db.refresh(application)

    if data.approve:
        notification_service.notify(
            db, application.applicant_id, "Adoption approved!",
            f"Congratulations! {listing.pet.name} is now yours. Their profile is in My pets.",
            f"/pets/{listing.pet_id}", email=True,
        )
    else:
        notification_service.notify(
            db, application.applicant_id, "Adoption application declined",
            f"{listing.shelter.name} declined your application for {listing.pet.name}."
            + (f" Note: {data.note}" if data.note else ""),
            "/adoption", email=True,
        )
    return to_application_response(application)


def to_application_response(a: AdoptionApplication) -> ApplicationResponse:
    return ApplicationResponse(
        id=a.id,
        listing_id=a.listing_id,
        pet_id=a.listing.pet_id,
        pet_name=a.listing.pet.name,
        shelter_name=a.listing.shelter.name,
        applicant_id=a.applicant_id,
        applicant_name=a.applicant.name,
        applicant_email=a.applicant.email,
        phone=a.phone,
        housing_details=a.housing_details,
        experience=a.experience,
        other_pets=a.other_pets,
        status=a.status,
        meeting_at=as_utc(a.meeting_at),
        shelter_note=a.shelter_note,
        created_at=a.created_at,
        decided_at=as_utc(a.decided_at),
    )


# ---- helpers ----
def _listing_responses(db: Session, listings: list[AdoptionListing], user: User) -> list[ListingResponse]:
    ids = [listing.id for listing in listings]
    counts = adoption_repository.count_applications(db, ids)
    mine = adoption_repository.my_statuses(db, user.id, ids)
    return [
        ListingResponse(
            id=listing.id,
            status=listing.status,
            description=listing.description,
            pet_id=listing.pet_id,
            pet_name=listing.pet.name,
            species=listing.pet.species,
            breed=listing.pet.breed,
            sex=listing.pet.sex,
            age_text=pet_service.age_text(listing.pet.birth_date),
            color=listing.pet.color,
            photo_url=listing.pet.photo_url,
            shelter_id=listing.shelter_id,
            shelter_name=listing.shelter.name,
            shelter_area=listing.shelter.area,
            shelter_phone=listing.shelter.phone,
            shelter_verified=listing.shelter.verification_status == VerificationStatus.VERIFIED,
            application_count=counts.get(listing.id, 0),
            my_application_status=mine.get(listing.id),
            created_at=listing.created_at,
        )
        for listing in listings
    ]


def _require_listing(db: Session, listing_id: int) -> AdoptionListing:
    listing = adoption_repository.find_listing(db, listing_id)
    if listing is None:
        raise ResourceNotFoundError("Listing", listing_id)
    return listing


def _require_own_listing(db: Session, listing_id: int, user: User) -> AdoptionListing:
    listing = _require_listing(db, listing_id)
    if listing.shelter.user_id != user.id:
        raise ForbiddenError("This listing belongs to another shelter")
    return listing


def _require_own_application(db: Session, application_id: int, user: User) -> AdoptionApplication:
    application = adoption_repository.find_application(db, application_id)
    if application is None:
        raise ResourceNotFoundError("Application", application_id)
    if application.listing.shelter.user_id != user.id:
        raise ForbiddenError("This application is for another shelter")
    return application
