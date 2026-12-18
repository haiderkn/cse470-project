from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.adoption_application import AdoptionApplication, ApplicationStatus
from app.models.adoption_listing import AdoptionListing, ListingStatus
from app.models.pet import Pet
from app.models.shelter import Shelter
from app.models.verification_status import VerificationStatus


# ---- Listings ----
def find_listing(db: Session, listing_id: int) -> AdoptionListing | None:
    return db.get(AdoptionListing, listing_id)


def search_listings(db: Session, species: str | None, area: str | None) -> list[AdoptionListing]:
    stmt = (
        select(AdoptionListing)
        .join(Pet, Pet.id == AdoptionListing.pet_id)
        .join(Shelter, Shelter.id == AdoptionListing.shelter_id)
        .where(
            AdoptionListing.status == ListingStatus.AVAILABLE,
            Shelter.verification_status == VerificationStatus.VERIFIED,
        )
    )
    if species:
        stmt = stmt.where(func.lower(Pet.species) == species.strip().lower())
    if area:
        stmt = stmt.where(Shelter.area.ilike(f"%{area.strip()}%"))
    return list(db.scalars(stmt.order_by(AdoptionListing.created_at.desc())).unique())


def find_listings_by_shelter(db: Session, shelter_id: int) -> list[AdoptionListing]:
    stmt = (
        select(AdoptionListing)
        .where(AdoptionListing.shelter_id == shelter_id)
        .order_by(AdoptionListing.created_at.desc())
    )
    return list(db.scalars(stmt).unique())


def save_listing(db: Session, listing: AdoptionListing) -> AdoptionListing:
    db.add(listing)
    db.commit()
    db.refresh(listing)
    return listing


# ---- Applications ----
def find_application(db: Session, application_id: int) -> AdoptionApplication | None:
    return db.get(AdoptionApplication, application_id)


def find_application_by(db: Session, listing_id: int, applicant_id: int) -> AdoptionApplication | None:
    return db.scalar(
        select(AdoptionApplication).where(
            AdoptionApplication.listing_id == listing_id,
            AdoptionApplication.applicant_id == applicant_id,
        )
    )


def find_applications_for_listing(db: Session, listing_id: int) -> list[AdoptionApplication]:
    stmt = (
        select(AdoptionApplication)
        .where(AdoptionApplication.listing_id == listing_id)
        .order_by(AdoptionApplication.created_at)
    )
    return list(db.scalars(stmt).unique())


def find_applications_by_applicant(db: Session, applicant_id: int) -> list[AdoptionApplication]:
    stmt = (
        select(AdoptionApplication)
        .where(AdoptionApplication.applicant_id == applicant_id)
        .order_by(AdoptionApplication.created_at.desc())
    )
    return list(db.scalars(stmt).unique())


def count_applications(db: Session, listing_ids: list[int]) -> dict[int, int]:
    if not listing_ids:
        return {}
    stmt = (
        select(AdoptionApplication.listing_id, func.count(AdoptionApplication.id))
        .where(AdoptionApplication.listing_id.in_(listing_ids))
        .group_by(AdoptionApplication.listing_id)
    )
    return dict(db.execute(stmt).all())


def my_statuses(db: Session, applicant_id: int, listing_ids: list[int]) -> dict[int, ApplicationStatus]:
    if not listing_ids:
        return {}
    stmt = select(AdoptionApplication.listing_id, AdoptionApplication.status).where(
        AdoptionApplication.applicant_id == applicant_id,
        AdoptionApplication.listing_id.in_(listing_ids),
    )
    return dict(db.execute(stmt).all())


def save_application(db: Session, application: AdoptionApplication) -> AdoptionApplication:
    db.add(application)
    db.commit()
    db.refresh(application)
    return application