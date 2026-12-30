from fastapi import Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import get_current_user, require_roles
from app.models.role import Role
from app.models.user import User
from app.services import community_service
from app.views.community import (
    AnswerRequest,
    AnswerResponse,
    ModerationQueueResponse,
    ModerationRequest,
    QuestionDetailResponse,
    QuestionRequest,
    QuestionSummaryResponse,
    VoteResponse,
)


def list_questions(
    q: str | None = None,
    tag: str | None = None,
    sort: str = Query(default="new", pattern="^(new|top)$"),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> list[QuestionSummaryResponse]:
    return community_service.search(db, user, q, tag, sort)


def ask_question(
    data: QuestionRequest, db: Session = Depends(get_db), user: User = Depends(get_current_user)
) -> QuestionDetailResponse:
    return community_service.ask(db, data, user)


def get_question(
    question_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)
) -> QuestionDetailResponse:
    return community_service.find_one(db, question_id, user)


def delete_question(question_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)) -> None:
    community_service.delete_question(db, question_id, user)


def answer_question(
    question_id: int, data: AnswerRequest, db: Session = Depends(get_db), user: User = Depends(get_current_user)
) -> AnswerResponse:
    return community_service.answer(db, question_id, data, user)


def delete_answer(answer_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)) -> None:
    community_service.delete_answer(db, answer_id, user)


def vote_question(question_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)) -> VoteResponse:
    """Toggle my upvote."""
    return community_service.toggle_vote(db, "QUESTION", question_id, user)


def vote_answer(answer_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)) -> VoteResponse:
    return community_service.toggle_vote(db, "ANSWER", answer_id, user)


def report_question(question_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)) -> None:
    community_service.report(db, "QUESTION", question_id, user)


def report_answer(answer_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)) -> None:
    community_service.report(db, "ANSWER", answer_id, user)


def moderate_question(
    question_id: int, data: ModerationRequest, db: Session = Depends(get_db), _: User = Depends(require_roles(Role.ADMIN))
) -> None:
    community_service.moderate(db, "QUESTION", question_id, data.hidden)


def moderate_answer(
    answer_id: int, data: ModerationRequest, db: Session = Depends(get_db), _: User = Depends(require_roles(Role.ADMIN))
) -> None:
    community_service.moderate(db, "ANSWER", answer_id, data.hidden)


def moderation_queue(db: Session = Depends(get_db), _: User = Depends(require_roles(Role.ADMIN))) -> ModerationQueueResponse:
    return ModerationQueueResponse(**community_service.moderation_queue(db))