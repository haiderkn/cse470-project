from datetime import datetime

from pydantic import Field

from app.views.auth import CamelModel

MEDICAL_DISCLAIMER = (
    "This looks like a health question. Community answers are not veterinary advice; "
    "please consult a qualified veterinarian."
)


class QuestionRequest(CamelModel):
    title: str = Field(min_length=8, max_length=200)
    body: str = Field(min_length=10, max_length=8000)
    tags: list[str] = Field(default_factory=list, max_length=5)


class AnswerRequest(CamelModel):
    body: str = Field(min_length=2, max_length=8000)


class ModerationRequest(CamelModel):
    hidden: bool


class AnswerResponse(CamelModel):
    id: int
    question_id: int
    body: str
    author_id: int
    author_name: str
    author_role: str
    upvotes: int
    voted_by_me: bool
    hidden: bool
    report_count: int
    created_at: datetime


class QuestionSummaryResponse(CamelModel):
    id: int
    title: str
    excerpt: str
    tags: list[str]
    is_medical: bool
    upvotes: int
    answer_count: int
    author_name: str
    hidden: bool
    report_count: int
    created_at: datetime


class QuestionDetailResponse(QuestionSummaryResponse):
    body: str
    author_id: int
    voted_by_me: bool
    disclaimer: str | None
    answers: list[AnswerResponse]


class VoteResponse(CamelModel):
    upvotes: int
    voted_by_me: bool


class ModerationQueueResponse(CamelModel):
    """Reported or hidden posts, for admins."""

    questions: list[QuestionSummaryResponse]
    answers: list[AnswerResponse]
