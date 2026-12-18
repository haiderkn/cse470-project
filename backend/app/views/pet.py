from datetime import date, datetime

from pydantic import Field, field_validator

from app.views.auth import CamelModel


class PetRequest(CamelModel):
    name: str = Field(min_length=1, max_length=100)
    species: str = Field(min_length=2, max_length=50, examples=["Dog", "Cat"])
    breed: str | None = Field(default=None, max_length=100)
    sex: str | None = Field(default=None, pattern="^(MALE|FEMALE|UNKNOWN)$")
    birth_date: date | None = None
    weight_kg: float | None = Field(default=None, gt=0, le=500)
    color: str | None = Field(default=None, max_length=100)
    care_notes: str | None = Field(default=None, max_length=4000)

    @field_validator("birth_date")
    @classmethod
    def not_in_future(cls, v: date | None) -> date | None:
        if v and v > date.today():
            raise ValueError("Birth date can't be in the future")
        return v


class PetResponse(CamelModel):
    id: int
    owner_id: int
    owner_name: str
    name: str
    species: str
    breed: str | None
    sex: str | None
    birth_date: date | None
    age_text: str | None
    weight_kg: float | None
    color: str | None
    photo_url: str | None
    care_notes: str | None
    allergies: list[str]
    is_mine: bool
    created_at: datetime
