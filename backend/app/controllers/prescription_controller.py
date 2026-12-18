from fastapi import Depends, Query
from fastapi.responses import Response
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.models.user import User
from app.services import prescription_service
from app.views.prescription import PrescriptionRequest, PrescriptionResponse


def create_prescription(
    data: PrescriptionRequest, db: Session = Depends(get_db), user: User = Depends(get_current_user)
) -> PrescriptionResponse:
    """Vets only, for a pet they have an appointment with."""
    return prescription_service.create(db, data, user)


def list_prescriptions(
    pet_id: int | None = Query(default=None, alias="petId", description="Omit to list the ones I wrote (vets)"),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> list[PrescriptionResponse]:
    if pet_id is None:
        return prescription_service.list_written_by_me(db, user)
    return prescription_service.list_for_pet(db, pet_id, user)


def get_prescription(
    prescription_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)
) -> PrescriptionResponse:
    return prescription_service.find_one(db, prescription_id, user)


def download_pdf(prescription_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)) -> Response:
    content, filename = prescription_service.pdf(db, prescription_id, user)
    return Response(
        content,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
