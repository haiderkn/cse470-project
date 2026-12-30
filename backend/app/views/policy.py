from datetime import datetime

from pydantic import Field

from app.views.auth import CamelModel


class PolicyRequest(CamelModel):
    title: str = Field(min_length=2, max_length=200)
    content: str = Field(min_length=10, max_length=50_000)


class PolicyResponse(CamelModel):
    slug: str
    title: str
    content: str
    updated_at: datetime


class HelplineView(CamelModel):
    phone: str = Field(default="", max_length=30)
    email: str = Field(default="", max_length=120)
    hours: str = Field(default="", max_length=120, examples=["Sat-Thu, 9 AM - 9 PM"])
    emergency_note: str = Field(default="", max_length=300)
