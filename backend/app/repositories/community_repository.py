from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.models.answer import Answer
from app.models.community_vote import CommunityVote
from app.models.question import Question


# ---- Questions ----
def find_question(db: Session, question_id: int) -> Question | None:
    return db.get(Question, question_id)


def search_questions(db: Session, q: str | None, tag: str | None, sort: str, include_hidden: bool) -> list[Question]:
    stmt = select(Question)
    if not include_hidden:
        stmt = stmt.where(Question.hidden.is_(False))
    if q:
        pattern = f"%{q.strip()}%"
        stmt = stmt.where(or_(Question.title.ilike(pattern), Question.body.ilike(pattern)))
    if tag:
        stmt = stmt.where(Question.tags.ilike(f"%{tag.strip().lower()}%"))
    order = Question.upvotes.desc() if sort == "top" else Question.created_at.desc()
    return list(db.scalars(stmt.order_by(order, Question.id.desc()).limit(200)))


def answer_counts(db: Session, question_ids: list[int]) -> dict[int, int]:
    if not question_ids:
        return {}
    stmt = (
        select(Answer.question_id, func.count(Answer.id))
        .where(Answer.question_id.in_(question_ids), Answer.hidden.is_(False))
        .group_by(Answer.question_id)
    )
    return dict(db.execute(stmt).all())


# ---- Answers ----
def find_answer(db: Session, answer_id: int) -> Answer | None:
    return db.get(Answer, answer_id)


def find_answers(db: Session, question_id: int, include_hidden: bool) -> list[Answer]:
    stmt = select(Answer).where(Answer.question_id == question_id)
    if not include_hidden:
        stmt = stmt.where(Answer.hidden.is_(False))
    return list(db.scalars(stmt.order_by(Answer.upvotes.desc(), Answer.created_at)))


# ---- Moderation ----
def find_flagged(db: Session) -> tuple[list[Question], list[Answer]]:
    questions = db.scalars(
        select(Question).where(or_(Question.report_count > 0, Question.hidden.is_(True)))
        .order_by(Question.report_count.desc())
    )
    answers = db.scalars(
        select(Answer).where(or_(Answer.report_count > 0, Answer.hidden.is_(True)))
        .order_by(Answer.report_count.desc())
    )
    return list(questions), list(answers)


# ---- Votes and reports ----
def find_vote(db: Session, user_id: int, kind: str, target_type: str, target_id: int) -> CommunityVote | None:
    return db.scalar(
        select(CommunityVote).where(
            CommunityVote.user_id == user_id,
            CommunityVote.kind == kind,
            CommunityVote.target_type == target_type,
            CommunityVote.target_id == target_id,
        )
    )


def voted_ids(db: Session, user_id: int, target_type: str, target_ids: list[int]) -> set[int]:
    if not target_ids:
        return set()
    stmt = select(CommunityVote.target_id).where(
        CommunityVote.user_id == user_id,
        CommunityVote.kind == "UPVOTE",
        CommunityVote.target_type == target_type,
        CommunityVote.target_id.in_(target_ids),
    )
    return set(db.scalars(stmt))


def add(db: Session, entity) -> None:
    db.add(entity)


def remove(db: Session, entity) -> None:
    db.delete(entity)


def commit(db: Session) -> None:
    db.commit()


def save(db: Session, entity):
    db.add(entity)
    db.commit()
    db.refresh(entity)
    return entity


def delete(db: Session, entity) -> None:
    db.delete(entity)
    db.commit()
