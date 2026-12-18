from datetime import date, datetime

from pydantic import Field

from app.models.adoption_application import ApplicationStatus
from app.models.adoption_listing import ListingStatus
from app.models.verification_status import VerificationStatus
from app.views.auth import CamelModel


class ShelterRequest(CamelModel):
    name: str = Field(min_length=2, max_length=200)
    registration_number: str = Field(min_length=2, max_length=100)
    address: str = Field(min_length=3, max_length=300)
    area: str = Field(min_length=2, max_length=100)
    phone: str = Field(min_length=5, max_length=30)
    description: str | None = Field(default=None, max_length=4000)


class ShelterResponse(CamelModel):
    id: int
    user_id: int
    name: str
    registration_number: str
    address: str
    area: str
    phone: str
    description: str | None
    verification_status: VerificationStatus
    created_at: datetime


class ListingRequest(CamelModel):
    """The shelter describes the pet; a pet profile is created for it."""

    pet_name: str = Field(min_length=1, max_length=100)
    species: str = Field(min_length=2, max_length=50)
    breed: str | None = Field(default=None, max_length=100)
    sex: str | None = Field(default=None, pattern="^(MALE|FEMALE|UNKNOWN)$")
    birth_date: date | None = None
    color: str | None = Field(default=None, max_length=100)
    description: str | None = Field(default=None, max_length=4000)


class ListingResponse(CamelModel):
    id: int
    status: ListingStatus
    description: str | None
    pet_id: int
    pet_name: str
    species: str
    breed: str | None
    sex: str | None
    age_text: str | None
    color: str | None
    photo_url: str | None
    shelter_id: int
    shelter_name: str
    shelter_area: str
    shelter_phone: str
    shelter_verified: bool
    application_count: int
    my_application_status: ApplicationStatus | None
    created_at: datetime


class ApplicationRequest(CamelModel):
    phone: str = Field(min_length=5, max_length=30)
    housing_details: str = Field(min_length=10, max_length=4000, description="Home type, space, who lives there")
    experience: str | None = Field(default=None, max_length=4000)
    other_pets: str | None = Field(default=None, max_length=500)


class MeetingRequest(CamelModel):
    meeting_at: datetime
    note: str | None = Field(default=None, max_length=1000)


class DecisionRequest(CamelModel):
    approve: bool
    note: str | None = Field(default=None, max_length=1000)


class ApplicationResponse(CamelModel):
    id: int
    listing_id: int
    pet_id: int
    pet_name: str
    shelter_name: str
    applicant_id: int
    applicant_name: str
    applicant_email: str
    phone: str
    housing_details: str
    experience: str | None
    other_pets: str | None
    status: ApplicationStatus
    meeting_at: datetime | None
    shelter_note: str | None
    created_at: datetime
    decided_at: datetime | None
