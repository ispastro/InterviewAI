"""Practice interviews from any job description.

    POST   /api/documents/extract-text                 text from an uploaded PDF, DOCX or TXT (nothing saved)
    POST   /api/me/practice-plans                      read a job description, design an interview for it
    GET    /api/me/practice-plans                      the user's plans, newest first
    GET    /api/me/practice-plans/{id}                 one plan
    POST   /api/me/practice-plans/{id}/regenerate      design it again from the same documents
    DELETE /api/me/practice-plans/{id}                 remove a plan

Plans are drafted on the user's own AI key (their default, or the one named),
with its analysis model.
"""

import logging
import uuid

from fastapi import APIRouter, Depends, File, Response, UploadFile, status
from sqlalchemy import select
from sqlalchemy.orm import load_only
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import NotFoundError
from app.database import get_db
from app.models import PracticePlan, User
from app.modules.ai_providers.service import ProviderFactory, get_provider_factory, get_provider_for_user
from app.modules.auth.dependencies import get_current_user
from app.modules.interview_plans.service import plan_snapshot
from app.modules.practice_plans.schemas import (
    ExtractedText,
    PracticePlanCreate,
    PracticePlanRegenerate,
    PracticePlanResponse,
    PracticePlanSummary,
)
from app.modules.practice_plans.service import PracticeDraft, draft_practice_plan, limit_plan_generation
from app.utils.text_extraction import extract_text_from_file

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api", tags=["Practice plans"])


@router.post("/documents/extract-text", response_model=ExtractedText)
async def extract_document_text(
    file: UploadFile = File(...),
    user: User = Depends(get_current_user),
) -> ExtractedText:
    text, _ = await extract_text_from_file(file)
    return ExtractedText(text=text, filename=file.filename or "", characters=len(text))


async def _get_plan(db: AsyncSession, user_id: uuid.UUID, plan_id: uuid.UUID) -> PracticePlan:
    result = await db.execute(
        select(PracticePlan).where(PracticePlan.id == plan_id, PracticePlan.user_id == user_id)
    )
    plan = result.scalar_one_or_none()
    if plan is None:
        raise NotFoundError("Practice plan not found")
    return plan


def _apply(row: PracticePlan, draft: PracticeDraft) -> None:
    brief = draft.extracted
    row.role_title = brief.brief.title[:200]
    row.company = brief.company[:200] if brief.company else None
    row.seniority = brief.seniority[:50] if brief.seniority else None
    row.requirements = list(brief.brief.requirements)
    row.culture_values = list(brief.brief.culture_values)
    for column, value in plan_snapshot(draft.plan).items():
        setattr(row, column, value)
    row.provider = draft.provider
    row.model = draft.model[:200]
    row.input_tokens = draft.meter.input_tokens
    row.output_tokens = draft.meter.output_tokens


async def _draft(db, user, factory, credential_id, job_description, cv_text, duration_minutes) -> PracticeDraft:
    provider = await get_provider_for_user(db, user.id, "analysis", credential_id, factory)
    limit_plan_generation(user.id)
    return await draft_practice_plan(provider, job_description, cv_text, duration_minutes)


@router.post("/me/practice-plans", response_model=PracticePlanResponse, status_code=status.HTTP_201_CREATED)
async def create_practice_plan(
    body: PracticePlanCreate,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    factory: ProviderFactory = Depends(get_provider_factory),
) -> PracticePlan:
    draft = await _draft(
        db, user, factory, body.credential_id, body.job_description, body.cv_text, body.duration_minutes
    )
    row = PracticePlan(user_id=user.id, job_description=body.job_description, cv_text=body.cv_text, version=1)
    _apply(row, draft)
    db.add(row)
    await db.flush()
    await db.refresh(row)
    logger.info("Practice plan %s created for user %s with %s", row.id, user.id, row.model)
    return row


@router.get("/me/practice-plans", response_model=list[PracticePlanSummary])
async def list_practice_plans(
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[PracticePlan]:
    result = await db.execute(
        select(PracticePlan)
        .options(load_only(
            PracticePlan.id, PracticePlan.role_title, PracticePlan.company, PracticePlan.seniority,
            PracticePlan.duration_minutes, PracticePlan.version, PracticePlan.created_at, PracticePlan.updated_at,
        ))
        .where(PracticePlan.user_id == user.id)
        .order_by(PracticePlan.created_at.desc(), PracticePlan.id.desc())
    )
    return list(result.scalars())


@router.get("/me/practice-plans/{plan_id}", response_model=PracticePlanResponse)
async def get_practice_plan(
    plan_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> PracticePlan:
    return await _get_plan(db, user.id, plan_id)


@router.post("/me/practice-plans/{plan_id}/regenerate", response_model=PracticePlanResponse)
async def regenerate_practice_plan(
    plan_id: uuid.UUID,
    body: PracticePlanRegenerate | None = None,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    factory: ProviderFactory = Depends(get_provider_factory),
) -> PracticePlan:
    body = body or PracticePlanRegenerate()
    row = await _get_plan(db, user.id, plan_id)
    duration = body.duration_minutes or row.duration_minutes
    draft = await _draft(db, user, factory, body.credential_id, row.job_description, row.cv_text, duration)
    _apply(row, draft)
    row.version += 1
    await db.flush()
    await db.refresh(row)
    return row


@router.delete("/me/practice-plans/{plan_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_practice_plan(
    plan_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> Response:
    await db.delete(await _get_plan(db, user.id, plan_id))
    return Response(status_code=status.HTTP_204_NO_CONTENT)
