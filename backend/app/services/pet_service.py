"""Business logic for pet profiles (F9).

Owners manage their pets. A vet or groomer who has an appointment for a pet may
view it (and its records), which is how vets see the medical history.
"""
from datetime import date

from fastapi import UploadFile
from sqlalchemy.orm import Session

from app.core.exceptions import ResourceNotFoundError
from app.core.storage import save_upload
from app.models.pet import Pet
from app.models.role import Role
from app.models.user import User
from app.repositories import appointment_repository, health_record_repository, pet_repository, provider_repository, user_repository
from app.views.pet import PetRequest, PetResponse


def list_mine(db: Session, user: User) -> list[PetResponse]:
    pets = pet_repository.find_by_owner(db, user.id)
    allergies = health_record_repository.allergies_for(db, [p.id for p in pets])
    return [to_response(db, p, user, allergies.get(p.id, [])) for p in pets]


def find_one(db: Session, pet_id: int, user: User) -> PetResponse:
    return to_response(db, require_viewable(db, pet_id, user), user)


def create(db: Session, data: PetRequest, user: User) -> PetResponse:
    pet = Pet(owner_id=user.id)
    _apply(pet, data)
    return to_response(db, pet_repository.save(db, pet), user)


def update(db: Session, pet_id: int, data: PetRequest, user: User) -> PetResponse:
    pet = require_owned(db, pet_id, user)
    _apply(pet, data)
    return to_response(db, pet_repository.save(db, pet), user)


def upload_photo(db: Session, pet_id: int, file: UploadFile, user: User) -> PetResponse:
    pet = require_owned(db, pet_id, user)
    pet.photo_url = save_upload(file, "pets")
    return to_response(db, pet_repository.save(db, pet), user)


def delete(db: Session, pet_id: int, user: User) -> None:
    pet_repository.delete(db, require_owned(db, pet_id, user))


def transfer_ownership(db: Session, pet: Pet, new_owner_id: int) -> None:
    """Used by adoption (F13): the adopter becomes the owner. Caller commits."""
    pet.owner_id = new_owner_id
    db.add(pet)


def require_owned(db: Session, pet_id: int, user: User) -> Pet:
    pet = pet_repository.find_by_id(db, pet_id)
    if pet is None or pet.owner_id != user.id:
        raise ResourceNotFoundError("Pet", pet_id)
    return pet


def require_viewable(db: Session, pet_id: int, user: User) -> Pet:
    """Owner, admin, or a provider who has an appointment for this pet."""
    pet = pet_repository.find_by_id(db, pet_id)
    if pet is None:
        raise ResourceNotFoundError("Pet", pet_id)
    if pet.owner_id == user.id or user.role == Role.ADMIN:
        return pet
    profile = provider_repository.find_by_user(db, user.id)
    if profile and appointment_repository.provider_has_seen_pet(db, profile.id, pet.id):
        return pet
    raise ResourceNotFoundError("Pet", pet_id)


def age_text(birth_date: date | None, today: date | None = None) -> str | None:
    if birth_date is None:
        return None
    today = today or date.today()
    months = (today.year - birth_date.year) * 12 + today.month - birth_date.month
    if today.day < birth_date.day:
        months -= 1
    months = max(months, 0)
    years, rest = divmod(months, 12)
    if years == 0:
        return f"{rest} month{'s' if rest != 1 else ''}"
    if rest == 0:
        return f"{years} year{'s' if years != 1 else ''}"
    return f"{years} y {rest} m"


def to_response(db: Session, pet: Pet, user: User, allergies: list[str] | None = None) -> PetResponse:
    if allergies is None:
        allergies = health_record_repository.allergies_for(db, [pet.id]).get(pet.id, [])
    owner = user if pet.owner_id == user.id else user_repository.find_by_id(db, pet.owner_id)
    return PetResponse(
        id=pet.id,
        owner_id=pet.owner_id,
        owner_name=owner.name if owner else "",
        name=pet.name,
        species=pet.species,
        breed=pet.breed,
        sex=pet.sex,
        birth_date=pet.birth_date,
        age_text=age_text(pet.birth_date),
        weight_kg=pet.weight_kg,
        color=pet.color,
        photo_url=pet.photo_url,
        care_notes=pet.care_notes,
        allergies=allergies,
        is_mine=pet.owner_id == user.id,
        created_at=pet.created_at,
    )


def _apply(pet: Pet, data: PetRequest) -> None:
    pet.name = data.name.strip()
    pet.species = data.species.strip().capitalize()
    pet.breed = data.breed
    pet.sex = data.sex
    pet.birth_date = data.birth_date
    pet.weight_kg = data.weight_kg
    pet.color = data.color
    pet.care_notes = data.care_notes
