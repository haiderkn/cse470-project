from datetime import datetime

from pydantic import Field

from app.models.verification_status import VerificationStatus
from app.views.auth import CamelModel


class ShopRequest(CamelModel):
    name: str = Field(min_length=2, max_length=200)
    trade_license_no: str = Field(min_length=3, max_length=100)
    address: str = Field(min_length=3, max_length=300)
    area: str = Field(min_length=2, max_length=100)
    phone: str = Field(min_length=5, max_length=30)
    description: str | None = Field(default=None, max_length=4000)


class ShopResponse(CamelModel):
    id: int
    owner_id: int
    name: str
    trade_license_no: str
    address: str
    area: str
    phone: str
    description: str | None
    verification_status: VerificationStatus
    review_note: str | None
    rating: float | None = None
    review_count: int = 0
    created_at: datetime
