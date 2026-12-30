"""Community Q&A with upvotes and moderation (F15).

- Questions about health get `isMedical` and show a "consult a vet" disclaimer.
- One upvote per person; voting again removes it.
- Anyone can report a post; it's hidden automatically after AUTO_HIDE_REPORTS
  reports, and admins can hide, restore or delete posts.
"""
import re

from sqlalchemy.orm import Session

from app.core.exceptions import BadRequestError, ForbiddenError, ResourceNotFoundError
from app.models.answer import Answer
from app.models.community_vote import CommunityVote
from app.models.question import Question
from app.models.role import Role
from app.models.user import User
from app.repositories import community_repository
from app.services import notification_service
from app.views.community import (
    MEDICAL_DISCLAIMER,
    AnswerRequest,
    AnswerResponse,
    QuestionDetailResponse,
    QuestionRequest,
    QuestionSummaryResponse,
    VoteResponse,
)

AUTO_HIDE_REPORTS = 3
MEDICAL_WORDS = re.compile(
    r"\b(vomit\w*|diarr\w*|bleed\w*|blood\w*|injur\w*|wound\w*|sick\w*|fever\w*|seizure\w*|infect\w*|"
    r"rash\w*|limp\w*|pain\w*|medicine\w*|medication\w*|dose\w*|dosage|poison\w*|toxic|swell\w*|lump\w*|"
    r"cough\w*|sneez\w*|symptom\w*|disease\w*|parasite\w*|worm\w*|tick\w*|flea\w*|allerg\w*|vaccin\w*|"
    r"diagnos\w*|not eating|lethargic|breathing)\b",
    re.IGNORECASE,
)


def is_medical(text: str) -> bool:
    return bool(MEDICAL_WORDS.search(text))


# ---- Questions ----
def search(db: Session, user: User, q: str | None, tag: str | None, sort: str) -> list[QuestionSummaryResponse]:
    questions = community_repository.search_questions(db, q, tag, sort, include_hidden=False)
    counts = community_repository.answer_counts(db, [x.id for x in questions])
    return [_summary(x, counts.get(x.id, 0)) for x in questions]


def find_one(db: Session, question_id: int, user: User) -> QuestionDetailResponse:
    question = _require_question(db, question_id)
    is_admin = user.role == Role.ADMIN
    if question.hidden and not is_admin and question.author_id != user.id:
        raise ResourceNotFoundError("Question", question_id)
    answers = community_repository.find_answers(db, question.id, include_hidden=is_admin)
    voted_answers = community_repository.voted_ids(db, user.id, "ANSWER", [a.id for a in answers])
    voted_question = community_repository.find_vote(db, user.id, "UPVOTE", "QUESTION", question.id) is not None
    summary = _summary(question, len([a for a in answers if not a.hidden]))
    return QuestionDetailResponse(
        **summary.model_dump(),
        body=question.body,
        author_id=question.author_id,
        voted_by_me=voted_question,
        disclaimer=MEDICAL_DISCLAIMER if question.is_medical else None,
        answers=[_answer(a, a.id in voted_answers) for a in answers],
    )


def ask(db: Session, data: QuestionRequest, user: User) -> QuestionDetailResponse:
    tags = sorted({t.strip().lower()[:30] for t in data.tags if t.strip()})
    question = community_repository.save(
        db,
        Question(
            author_id=user.id,
            title=data.title.strip(),
            body=data.body.strip(),
            tags=",".join(tags) or None,
            is_medical=is_medical(f"{data.title} {data.body} {' '.join(tags)}"),
        ),
    )
    return find_one(db, question.id, user)


def delete_question(db: Session, question_id: int, user: User) -> None:
    question = _require_question(db, question_id)
    if question.author_id != user.id and user.role != Role.ADMIN:
        raise ForbiddenError("You can only delete your own question")
    community_repository.delete(db, question)


# ---- Answers ----
def answer(db: Session, question_id: int, data: AnswerRequest, user: User) -> AnswerResponse:
    question = _require_question(db, question_id)
    if question.hidden:
        raise BadRequestError("This question is hidden by moderators")
    created = community_repository.save(
        db, Answer(question_id=question.id, author_id=user.id, body=data.body.strip())
    )
    if question.author_id != user.id:
        notification_service.notify(
            db, question.author_id, "New answer to your question",
            f"{user.name} answered \"{question.title[:80]}\".", f"/community/{question.id}",
        )
    return _answer(created, False)


def delete_answer(db: Session, answer_id: int, user: User) -> None:
    item = _require_answer(db, answer_id)
    if item.author_id != user.id and user.role != Role.ADMIN:
        raise ForbiddenError("You can only delete your own answer")
    community_repository.delete(db, item)


# ---- Votes, reports, moderation ----
def toggle_vote(db: Session, target_type: str, target_id: int, user: User) -> VoteResponse:
    target = _require_target(db, target_type, target_id)
    if target.author_id == user.id:
        raise BadRequestError("You can't upvote your own post")
    existing = community_repository.find_vote(db, user.id, "UPVOTE", target_type, target_id)
    if existing:
        community_repository.remove(db, existing)
        target.upvotes = max(0, target.upvotes - 1)
    else:
        community_repository.add(
            db, CommunityVote(user_id=user.id, kind="UPVOTE", target_type=target_type, target_id=target_id)
        )
        target.upvotes += 1
    community_repository.add(db, target)
    community_repository.commit(db)
    return VoteResponse(upvotes=target.upvotes, voted_by_me=existing is None)


def report(db: Session, target_type: str, target_id: int, user: User) -> None:
    target = _require_target(db, target_type, target_id)
    if community_repository.find_vote(db, user.id, "REPORT", target_type, target_id):
        return  # already reported; reporting twice changes nothing
    community_repository.add(
        db, CommunityVote(user_id=user.id, kind="REPORT", target_type=target_type, target_id=target_id)
    )
    target.report_count += 1
    if target.report_count >= AUTO_HIDE_REPORTS:
        target.hidden = True
    community_repository.add(db, target)
    community_repository.commit(db)


def moderate(db: Session, target_type: str, target_id: int, hidden: bool) -> None:
    target = _require_target(db, target_type, target_id)
    target.hidden = hidden
    if not hidden:
        target.report_count = 0
    community_repository.save(db, target)


def moderation_queue(db: Session) -> dict:
    questions, answers = community_repository.find_flagged(db)
    counts = community_repository.answer_counts(db, [q.id for q in questions])
    return {
        "questions": [_summary(q, counts.get(q.id, 0)) for q in questions],
        "answers": [_answer(a, False) for a in answers],
    }


# ---- helpers ----
def _summary(question: Question, answer_count: int) -> QuestionSummaryResponse:
    body = question.body.strip()
    return QuestionSummaryResponse(
        id=question.id,
        title=question.title,
        excerpt=body[:180] + ("…" if len(body) > 180 else ""),
        tags=question.tags.split(",") if question.tags else [],
        is_medical=question.is_medical,
        upvotes=question.upvotes,
        answer_count=answer_count,
        author_name=question.author.name,
        hidden=question.hidden,
        report_count=question.report_count,
        created_at=question.created_at,
    )


def _answer(item: Answer, voted: bool) -> AnswerResponse:
    return AnswerResponse(
        id=item.id,
        question_id=item.question_id,
        body=item.body,
        author_id=item.author_id,
        author_name=item.author.name,
        author_role=item.author.role.value,
        upvotes=item.upvotes,
        voted_by_me=voted,
        hidden=item.hidden,
        report_count=item.report_count,
        created_at=item.created_at,
    )


def _require_question(db: Session, question_id: int) -> Question:
    question = community_repository.find_question(db, question_id)
    if question is None:
        raise ResourceNotFoundError("Question", question_id)
    return question


def _require_answer(db: Session, answer_id: int) -> Answer:
    item = community_repository.find_answer(db, answer_id)
    if item is None:
        raise ResourceNotFoundError("Answer", answer_id)
    return item


def _require_target(db: Session, target_type: str, target_id: int):
    return _require_question(db, target_id) if target_type == "QUESTION" else _require_answer(db, target_id)
