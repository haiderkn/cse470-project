from fastapi import APIRouter, Depends, status

from app.controllers import community_controller
from app.core.dependencies import bearer_scheme
from app.routes import paths
from app.views.community import (
    AnswerResponse,
    ModerationQueueResponse,
    QuestionDetailResponse,
    QuestionSummaryResponse,
    VoteResponse,
)

router = APIRouter(prefix=paths.COMMUNITY, tags=["Community Q&A (F15)"], dependencies=[Depends(bearer_scheme)])

router.add_api_route(
    paths.QUESTIONS, community_controller.list_questions, methods=["GET"],
    response_model=list[QuestionSummaryResponse], summary="Browse questions",
)
router.add_api_route(
    paths.QUESTIONS, community_controller.ask_question, methods=["POST"],
    response_model=QuestionDetailResponse, status_code=status.HTTP_201_CREATED, summary="Ask a question",
)
router.add_api_route(
    paths.MODERATION_QUEUE, community_controller.moderation_queue, methods=["GET"],
    response_model=ModerationQueueResponse, summary="Admin: reported and hidden posts",
)
router.add_api_route(
    paths.QUESTION_BY_ID, community_controller.get_question, methods=["GET"],
    response_model=QuestionDetailResponse, summary="Question with answers",
)
router.add_api_route(
    paths.QUESTION_BY_ID, community_controller.delete_question, methods=["DELETE"],
    status_code=status.HTTP_204_NO_CONTENT, summary="Delete (author or admin)",
)
router.add_api_route(
    paths.QUESTION_VOTE, community_controller.vote_question, methods=["POST"],
    response_model=VoteResponse, summary="Toggle upvote",
)
router.add_api_route(
    paths.QUESTION_REPORT, community_controller.report_question, methods=["POST"],
    status_code=status.HTTP_204_NO_CONTENT, summary="Report to moderators",
)
router.add_api_route(
    paths.QUESTION_MODERATION, community_controller.moderate_question, methods=["PUT"],
    status_code=status.HTTP_204_NO_CONTENT, summary="Admin: hide or restore",
)
router.add_api_route(
    paths.QUESTION_ANSWERS, community_controller.answer_question, methods=["POST"],
    response_model=AnswerResponse, status_code=status.HTTP_201_CREATED, summary="Answer a question",
)
router.add_api_route(
    paths.ANSWER_BY_ID, community_controller.delete_answer, methods=["DELETE"],
    status_code=status.HTTP_204_NO_CONTENT, summary="Delete (author or admin)",
)
router.add_api_route(
    paths.ANSWER_VOTE, community_controller.vote_answer, methods=["POST"],
    response_model=VoteResponse, summary="Toggle upvote",
)
router.add_api_route(
    paths.ANSWER_REPORT, community_controller.report_answer, methods=["POST"],
    status_code=status.HTTP_204_NO_CONTENT, summary="Report to moderators",
)
router.add_api_route(
    paths.ANSWER_MODERATION, community_controller.moderate_answer, methods=["PUT"],
    status_code=status.HTTP_204_NO_CONTENT, summary="Admin: hide or restore",
)
