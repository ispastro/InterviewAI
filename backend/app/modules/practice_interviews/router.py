"""Practice interviews: a practice plan run on the user's own AI key.

    POST   /api/me/practice-interviews                 start one from a plan (first question included)
    GET    /api/me/practice-interviews                 the user's interviews, newest first (?plan_id=)
    GET    /api/me/practice-interviews/{id}            one interview with every turn
    POST   /api/me/practice-interviews/{id}/answers    answer the current question, get the next one
    POST   /api/me/practice-interviews/{id}/end        stop early
    POST   /api/me/practice-interviews/{id}/feedback   write the feedback (once; later calls return it)
    DELETE /api/me/practice-interviews/{id}            remove one

Plain requests rather than a WebSocket: each answer is one short request, so
no session lives in server memory and the login token never goes in a URL.
"""

import uuid
from typing import List, Optional

from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models import PracticeInterview, User
from app.modules.ai_providers.service import ProviderFactory, get_provider_factory
from app.modules.auth.dependencies import get_current_user
from app.modules.practice_interviews import conductor, service
from app.modules.practice_interviews.schemas import (
    AnswerSubmit,
    PracticeInterviewResponse,
    PracticeInterviewStart,
    PracticeInterviewSummary,
    TurnResponse,
)

router = APIRouter(prefix="/api/me/practice-interviews", tags=["Practice interviews"])


def _response(interview: PracticeInterview) -> PracticeInterviewResponse:
    at = conductor.now() if interview.status == service.IN_PROGRESS else None
    return PracticeInterviewResponse(
        **PracticeInterviewSummary.model_validate(interview).model_dump(),
        question_index=interview.question_index,
        question_count=len(interview.questions),
        elapsed_seconds=round(conductor.elapsed_seconds(interview.turns, at), 1),
        turns=[TurnResponse.model_validate(t) for t in interview.turns],
        feedback=interview.feedback,
        provider=interview.provider,
        model=interview.model,
        input_tokens=interview.input_tokens,
        output_tokens=interview.output_tokens,
    )


@router.post("", response_model=PracticeInterviewResponse, status_code=status.HTTP_201_CREATED)
async def start_practice_interview(
    body: PracticeInterviewStart,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> PracticeInterviewResponse:
    return _response(await service.start_interview(db, user.id, body.plan_id, body.credential_id))


@router.get("", response_model=List[PracticeInterviewSummary])
async def list_practice_interviews(
    plan_id: Optional[uuid.UUID] = None,
    limit: Optional[int] = Query(None, ge=1, le=100),
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> List[PracticeInterview]:
    return await service.list_interviews(db, user.id, plan_id, limit=limit)


@router.get("/{interview_id}", response_model=PracticeInterviewResponse)
async def get_practice_interview(
    interview_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> PracticeInterviewResponse:
    return _response(await service.get_interview(db, user.id, interview_id))


@router.post("/{interview_id}/answers", response_model=PracticeInterviewResponse)
async def answer_question(
    interview_id: uuid.UUID,
    body: AnswerSubmit,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    factory: ProviderFactory = Depends(get_provider_factory),
) -> PracticeInterviewResponse:
    return _response(await service.answer(db, user.id, interview_id, body.text, body.source, factory))


@router.post("/{interview_id}/end", response_model=PracticeInterviewResponse)
async def end_practice_interview(
    interview_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> PracticeInterviewResponse:
    return _response(await service.end_early(db, user.id, interview_id))


@router.post("/{interview_id}/feedback", response_model=PracticeInterviewResponse)
async def practice_interview_feedback(
    interview_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    factory: ProviderFactory = Depends(get_provider_factory),
) -> PracticeInterviewResponse:
    return _response(await service.score(db, user.id, interview_id, factory))


@router.delete("/{interview_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_practice_interview(
    interview_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> Response:
    await db.delete(await service.get_interview(db, user.id, interview_id))
    return Response(status_code=status.HTTP_204_NO_CONTENT)
