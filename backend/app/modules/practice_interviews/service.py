"""Starting, advancing, ending and scoring practice interviews.

Every step is one short request that reads the interview from the database,
changes it and writes it back, so nothing is kept in server memory: a restart
or a second server loses nothing, and an interview can be resumed later. The
interview row is locked while an answer is handled, so a double submit cannot
skip a question.

Model calls go to the user's own key: the conversation model while the
interview runs, the analysis model for feedback. If a call fails with a
provider error (bad key, no credit, rate limit) the whole request is rolled
back, answer included, so the candidate can simply send it again.
"""

import logging
import uuid
from typing import Any, Dict, List, Optional

from sqlalchemy import select
from sqlalchemy.orm import defer, raiseload
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import ConflictError, NotFoundError, ValidationError
from app.core.rate_limit import SlidingWindowLimiter
from app.models import AICredential, PracticeInterview, PracticeInterviewTurn, PracticePlan
from app.modules.ai_providers.base import ChatProvider
from app.modules.ai_providers.service import ProviderFactory, get_provider_for_user
from app.modules.practice_interviews import conductor
from app.modules.practice_interviews.conductor import Exchange
from app.modules.practice_interviews.feedback import overall_score, write_feedback
from app.modules.practice_plans.generation import UsageMeter

logger = logging.getLogger(__name__)

IN_PROGRESS, FINISHED, SCORED = "in_progress", "finished", "scored"

# Each start and each feedback costs the user model calls on their own key;
# these stop a runaway client from spending it.
start_limiter = SlidingWindowLimiter(20, 3600)
feedback_limiter = SlidingWindowLimiter(10, 3600)


async def get_interview(
    db: AsyncSession, user_id: uuid.UUID, interview_id: uuid.UUID, *, lock: bool = False
) -> PracticeInterview:
    query = select(PracticeInterview).where(
        PracticeInterview.id == interview_id, PracticeInterview.user_id == user_id
    )
    if lock:
        query = query.with_for_update()
    interview = (await db.execute(query)).scalar_one_or_none()
    if interview is None:
        raise NotFoundError("Interview not found")
    return interview


async def list_interviews(
    db: AsyncSession, user_id: uuid.UUID, plan_id: Optional[uuid.UUID] = None, *, limit: Optional[int] = None
) -> List[PracticeInterview]:
    query = select(PracticeInterview).where(PracticeInterview.user_id == user_id)
    if plan_id is not None:
        query = query.where(PracticeInterview.plan_id == plan_id)
    # List responses only need metadata. Do not fetch transcripts or AI payloads.
    query = query.options(
        raiseload(PracticeInterview.turns),
        defer(PracticeInterview.feedback),
        defer(PracticeInterview.questions),
        defer(PracticeInterview.competencies),
    ).order_by(PracticeInterview.created_at.desc(), PracticeInterview.id.desc())
    if limit is not None:
        query = query.limit(limit)
    result = await db.execute(query)
    return list(result.scalars())


async def _credential_id(
    db: AsyncSession, user_id: uuid.UUID, credential_id: Optional[uuid.UUID]
) -> uuid.UUID:
    """The key to run on: the one named, or the user's default."""
    query = select(AICredential.id).where(AICredential.user_id == user_id)
    query = query.where(AICredential.id == credential_id) if credential_id else query.where(
        AICredential.is_default.is_(True)
    )
    found = (await db.execute(query)).scalar_one_or_none()
    if found is None:
        if credential_id:
            raise NotFoundError("AI provider key not found")
        raise NotFoundError("Add an AI provider key to start interviewing")
    return found


def _add_turn(interview: PracticeInterview, kind: str, text: str, question_id: Optional[str]) -> None:
    interview.turns.append(
        PracticeInterviewTurn(
            user_id=interview.user_id,
            seq=len(interview.turns) + 1,
            kind=kind,
            ai_text=text,
            question_id=question_id,
            asked_at=conductor.now(),
        )
    )


def _finish(interview: PracticeInterview, reason: str) -> None:
    interview.status = FINISHED
    interview.ended_reason = reason
    interview.finished_at = conductor.now()


def _record_usage(interview: PracticeInterview, provider: ChatProvider, meter: UsageMeter) -> None:
    interview.provider = provider.provider
    interview.model = (provider.model or "")[:200]
    interview.input_tokens += meter.input_tokens
    interview.output_tokens += meter.output_tokens


async def start_interview(
    db: AsyncSession,
    user_id: uuid.UUID,
    plan_id: uuid.UUID,
    credential_id: Optional[uuid.UUID] = None,
) -> PracticeInterview:
    plan = (await db.execute(
        select(PracticePlan).where(PracticePlan.id == plan_id, PracticePlan.user_id == user_id)
    )).scalar_one_or_none()
    if plan is None:
        raise NotFoundError("Practice plan not found")
    if not plan.questions:
        raise ValidationError("This plan has no questions", "Regenerate the plan, then start again")
    key_id = await _credential_id(db, user_id, credential_id)
    start_limiter.hit(user_id, message="Too many interviews started in the last hour. Try again later.")

    interview = PracticeInterview(
        user_id=user_id,
        plan_id=plan.id,
        credential_id=key_id,
        role_title=plan.role_title,
        company=plan.company,
        duration_minutes=plan.duration_minutes,
        competencies=list(plan.competencies),
        questions=list(plan.questions),
        status=IN_PROGRESS,
        question_index=0,
        extra_turns=0,
        turns=[],
    )
    first = plan.questions[0]
    _add_turn(
        interview, "main",
        conductor.opening(plan.role_title, plan.company, plan.duration_minutes, first["text"]),
        first.get("id"),
    )
    db.add(interview)
    await db.flush()
    return interview


async def answer(
    db: AsyncSession,
    user_id: uuid.UUID,
    interview_id: uuid.UUID,
    text: str,
    source: str,
    factory: ProviderFactory,
) -> PracticeInterview:
    interview = await get_interview(db, user_id, interview_id, lock=True)
    if interview.status != IN_PROGRESS:
        raise ConflictError("This interview has finished")
    current_turn = interview.turns[-1]
    if current_turn.answer is not None:
        raise ConflictError("This question was already answered", "Reload the interview")

    current_turn.answer = text
    current_turn.answer_source = source
    current_turn.answered_at = conductor.now()

    questions = interview.questions
    index = interview.question_index
    question = questions[index]
    total_seconds = interview.duration_minutes * 60
    remaining = total_seconds - conductor.elapsed_seconds(interview.turns)
    remaining_main = len(questions) - index - 1

    if remaining <= 0:
        _add_turn(interview, "closing", conductor.TIME_UP_CLOSING, None)
        _finish(interview, "time_up")
        await db.flush()
        return interview

    allow_extra = conductor.may_add_turn(
        interview.extra_turns, remaining, remaining_main, total_seconds / len(questions)
    )
    thread = [
        Exchange(t.kind, t.ai_text, t.answer)
        for t in interview.turns
        if t.question_id == question.get("id")
    ]
    competency = next(
        (c for c in interview.competencies if c.get("id") == question.get("competency_id")), None
    )
    provider = await get_provider_for_user(db, user_id, "conversation", interview.credential_id, factory)
    meter = UsageMeter()
    decision = await conductor.decide(
        provider, meter, question, competency, thread,
        allow_extra=allow_extra, is_last_question=remaining_main == 0,
    )
    _record_usage(interview, provider, meter)

    if decision.action in ("follow_up", "clarify"):
        interview.extra_turns += 1
        _add_turn(interview, decision.action, conductor.compose(decision, None, ""), question.get("id"))
    elif remaining_main > 0:
        interview.question_index = index + 1
        interview.extra_turns = 0
        upcoming = questions[index + 1]
        _add_turn(interview, "main", conductor.compose(decision, upcoming["text"], ""), upcoming.get("id"))
    else:
        _add_turn(interview, "closing", conductor.compose(decision, None, conductor.CLOSING), None)
        _finish(interview, "completed")
    await db.flush()
    return interview


async def end_early(db: AsyncSession, user_id: uuid.UUID, interview_id: uuid.UUID) -> PracticeInterview:
    interview = await get_interview(db, user_id, interview_id, lock=True)
    if interview.status == IN_PROGRESS:
        _finish(interview, "ended_early")
        await db.flush()
    return interview


def _empty_feedback(interview: PracticeInterview) -> Dict[str, Any]:
    return {
        "summary": "No answers were given, so there is nothing to give feedback on yet.",
        "skills": [
            {"id": c.get("id"), "name": c.get("name"), "weight": c.get("weight", 2), "level": None,
             "level_label": None, "quotes": [], "went_well": "", "to_improve": ""}
            for c in interview.competencies
        ],
        "strengths": [],
        "next_steps": ["Start a new interview and answer at least a few questions."],
    }


async def score(
    db: AsyncSession, user_id: uuid.UUID, interview_id: uuid.UUID, factory: ProviderFactory
) -> PracticeInterview:
    interview = await get_interview(db, user_id, interview_id, lock=True)
    if interview.status == SCORED:
        return interview
    if interview.status != FINISHED:
        raise ConflictError("Finish the interview before asking for feedback")

    exchanges = [Exchange(t.kind, t.ai_text, t.answer) for t in interview.turns]
    if not any(e.answer for e in exchanges):
        feedback = _empty_feedback(interview)
    else:
        feedback_limiter.hit(user_id, message="Too many feedback requests in the last hour. Try again later.")
        provider = await get_provider_for_user(db, user_id, "analysis", interview.credential_id, factory)
        meter = UsageMeter()
        feedback = await write_feedback(provider, meter, interview.competencies, exchanges)
        _record_usage(interview, provider, meter)

    interview.feedback = feedback
    interview.overall_score = overall_score(feedback["skills"])
    interview.status = SCORED
    await db.flush()
    return interview
