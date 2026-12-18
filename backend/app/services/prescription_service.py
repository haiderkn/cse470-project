"""Business logic for e-prescriptions (F7).

A vet can prescribe only for a pet they have an appointment with. Saving a
prescription also adds it to the pet's health record (F10) and, optionally,
creates medication reminders in the care plan (F8). It can be downloaded as PDF.
"""
from fpdf import FPDF
from sqlalchemy.orm import Session

from app.core.exceptions import BadRequestError, ForbiddenError, ResourceNotFoundError
from app.core.timeutils import to_local, utc_now
from app.models.health_record import HealthRecord, RecordType
from app.models.prescription import Prescription
from app.models.prescription_item import PrescriptionItem
from app.models.role import Role
from app.models.user import User
from app.repositories import (
    appointment_repository,
    health_record_repository,
    prescription_repository,
    provider_repository,
)
from app.services import care_task_service, notification_service, pet_service
from app.views.prescription import PrescriptionItemView, PrescriptionRequest, PrescriptionResponse


def create(db: Session, data: PrescriptionRequest, user: User) -> PrescriptionResponse:
    if user.role != Role.VET:
        raise ForbiddenError("Only veterinarians can write prescriptions")
    profile = provider_repository.find_by_user(db, user.id)
    pet = pet_service.require_viewable(db, data.pet_id, user)  # vets need an appointment with the pet
    if profile is None:
        raise ForbiddenError("Set up your provider profile first")
    if data.appointment_id is not None:
        appointment = appointment_repository.find_by_id(db, data.appointment_id)
        if appointment is None or appointment.provider_id != profile.id or appointment.pet_id != pet.id:
            raise BadRequestError("That appointment isn't yours for this pet")

    prescription = Prescription(
        pet_id=pet.id,
        vet_id=user.id,
        appointment_id=data.appointment_id,
        diagnosis=data.diagnosis.strip(),
        instructions=data.instructions,
        issued_at=utc_now(),
        items=[PrescriptionItem(**item.model_dump()) for item in data.items],
    )
    prescription_repository.add(db, prescription)

    lines = [f"- {i.medication}: {i.dosage}, {i.times_per_day}x a day for {i.duration_days} days" for i in data.items]
    health_record_repository.add(
        db,
        HealthRecord(
            pet_id=pet.id,
            record_type=RecordType.PRESCRIPTION,
            title=f"Prescription: {prescription.diagnosis}",
            details="\n".join(lines + ([data.instructions] if data.instructions else [])),
            record_date=to_local(prescription.issued_at).date(),
            vet_name=user.name,
            created_by_id=user.id,
            appointment_id=data.appointment_id,
            prescription_id=prescription.id,
        ),
    )
    if data.create_reminders:
        care_task_service.create_medication_tasks(db, prescription, pet.owner_id)
    db.commit()
    db.refresh(prescription)

    notification_service.notify(
        db, pet.owner_id, "New prescription",
        f"Dr. {user.name} wrote a prescription for {pet.name}. Medication reminders were added to the care plan."
        if data.create_reminders else f"Dr. {user.name} wrote a prescription for {pet.name}.",
        f"/pets/{pet.id}", email=True,
    )
    return to_response(prescription)


def list_for_pet(db: Session, pet_id: int, user: User) -> list[PrescriptionResponse]:
    pet_service.require_viewable(db, pet_id, user)
    return [to_response(p) for p in prescription_repository.find_by_pet(db, pet_id)]


def list_written_by_me(db: Session, user: User) -> list[PrescriptionResponse]:
    return [to_response(p) for p in prescription_repository.find_by_vet(db, user.id)]


def find_one(db: Session, prescription_id: int, user: User) -> PrescriptionResponse:
    return to_response(_require_viewable(db, prescription_id, user))


def pdf(db: Session, prescription_id: int, user: User) -> tuple[bytes, str]:
    """Return (PDF bytes, file name)."""
    p = _require_viewable(db, prescription_id, user)
    doc = FPDF(format="A4")
    doc.set_auto_page_break(auto=True, margin=18)
    doc.add_page()
    doc.set_font("Helvetica", "B", 18)
    doc.cell(0, 10, "PetCare BD - Prescription", new_x="LMARGIN", new_y="NEXT")
    doc.set_font("Helvetica", "", 10)
    doc.cell(0, 6, _latin(f"Rx #{p.id}   Issued {to_local(p.issued_at).strftime('%d %b %Y, %I:%M %p')}"), new_x="LMARGIN", new_y="NEXT")
    doc.ln(4)

    _pair(doc, "Veterinarian", f"Dr. {p.vet.name} ({p.vet.email})")
    _pair(doc, "Pet", f"{p.pet.name} - {p.pet.species}{', ' + p.pet.breed if p.pet.breed else ''}")
    if p.pet.weight_kg:
        _pair(doc, "Weight", f"{p.pet.weight_kg} kg")
    _pair(doc, "Diagnosis", p.diagnosis)
    doc.ln(4)

    doc.set_font("Helvetica", "B", 11)
    widths = (60, 35, 30, 25, 40)
    for title, width in zip(("Medicine", "Dose", "Times/day", "Days", "Notes"), widths):
        doc.cell(width, 8, title, border=1)
    doc.ln()
    doc.set_font("Helvetica", "", 10)
    for item in p.items:
        values = (item.medication, item.dosage, str(item.times_per_day), str(item.duration_days), item.notes or "")
        for value, width in zip(values, widths):
            doc.cell(width, 8, _latin(value)[:40], border=1)
        doc.ln()

    if p.instructions:
        doc.ln(4)
        doc.set_font("Helvetica", "B", 11)
        doc.cell(0, 7, "Instructions", new_x="LMARGIN", new_y="NEXT")
        doc.set_font("Helvetica", "", 10)
        doc.multi_cell(0, 6, _latin(p.instructions), new_x="LMARGIN", new_y="NEXT")

    doc.ln(10)
    doc.set_font("Helvetica", "I", 9)
    doc.multi_cell(
        0, 5, "Generated by PetCare BD. Follow your veterinarian's advice; contact them if symptoms worsen.",
        new_x="LMARGIN", new_y="NEXT",
    )
    return bytes(doc.output()), f"prescription-{p.id}.pdf"


def to_response(p: Prescription) -> PrescriptionResponse:
    return PrescriptionResponse(
        id=p.id,
        pet_id=p.pet_id,
        pet_name=p.pet.name,
        vet_id=p.vet_id,
        vet_name=p.vet.name,
        appointment_id=p.appointment_id,
        diagnosis=p.diagnosis,
        instructions=p.instructions,
        items=[PrescriptionItemView.model_validate(i) for i in p.items],
        issued_at=p.issued_at,
    )


def _require_viewable(db: Session, prescription_id: int, user: User) -> Prescription:
    p = prescription_repository.find_by_id(db, prescription_id)
    if p is None:
        raise ResourceNotFoundError("Prescription", prescription_id)
    if p.vet_id != user.id:
        pet_service.require_viewable(db, p.pet_id, user)
    return p


def _pair(doc: FPDF, label: str, value: str) -> None:
    doc.set_font("Helvetica", "B", 10)
    doc.cell(35, 7, label)
    doc.set_font("Helvetica", "", 10)
    doc.multi_cell(0, 7, _latin(value), new_x="LMARGIN", new_y="NEXT")


def _latin(text: str) -> str:
    """The built-in PDF font only covers Latin-1; replace other characters."""
    return text.encode("latin-1", "replace").decode("latin-1")
