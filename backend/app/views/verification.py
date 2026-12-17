from pydantic import Field

from app.models.verification_status import VerificationStatus
from app.views.auth import CamelModel


class VerificationRequest(CamelModel):
    """Admin decision for a clinic, provider, shelter or shop."""

    status: VerificationStatus
    note: str | None = Field(default=None, max_length=500)
