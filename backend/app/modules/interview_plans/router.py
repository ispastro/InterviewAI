"""Company profile and interview plan endpoints.

    GET  /api/organizations/{org}/profile                  viewer
    PUT  /api/organizations/{org}/profile                  admin
    POST /api/organizations/{org}/jobs/{job}/plan/generate recruiter
    GET  /api/organizations/{org}/jobs/{job}/plan          viewer
    PUT  /api/organizations/{org}/jobs/{job}/plan          recruiter
    POST /api/organizations/{org}/jobs/{job}/plan/approve  recruiter
"""

import uuid
from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import ConflictError, NotFoundError
from app.database import get_db
from app.models import CompanyProfile, InterviewPlan, Job, PlanStatus
from app.modules.interview_plans.schemas import (
    CompanyProfileResponse,
    CompanyProfileUpdate,
    InterviewPlanResponse,
    PlanContent,
)
from app.modules.interview_plans.service import (
    PlanGenerator,
    check_grounding,
    generate_plan,
    get_plan_generator,
    plan_snapshot,
)
from app.modules.organizations.audit import record_audit
from app.modules.organizations.dependencies import (
    OrganizationContext,
    require_admin,
    require_recruiter,
    require_viewer,
)

router = APIRouter(prefix="/api/organizations/{organization_id}", tags=["Interview plans"])


async def _get_profile(db: AsyncSession, ctx: OrganizationContext) -> Optional[CompanyProfile]:
    result = await db.execute(
        select(CompanyProfile).where(CompanyProfile.organization_id == ctx.organization_id)
    )
    return result.scalar_one_or_none()


async def _get_job(db: AsyncSession, ctx: OrganizationContext, job_id: uuid.UUID) -> Job:
    result = await db.execute(
        select(Job).where(Job.id == job_id, Job.organization_id == ctx.organization_id)
    )
    job = result.scalar_one_or_none()
    if job is None:
        raise NotFoundError("Job not found")
    return job


async def _get_plan(db: AsyncSession, ctx: OrganizationContext, job_id: uuid.UUID) -> Optional[InterviewPlan]:
    result = await db.execute(
        select(InterviewPlan).where(
            InterviewPlan.job_id == job_id, InterviewPlan.organization_id == ctx.organization_id
        )
    )
    return result.scalar_one_or_none()


# ---------------------------------------------------------------------------
# Company profile
# ---------------------------------------------------------------------------


@router.get("/profile", response_model=CompanyProfileResponse)
async def get_profile(
    ctx: OrganizationContext = Depends(require_viewer),
    db: AsyncSession = Depends(get_db),
):
    profile = await _get_profile(db, ctx)
    if profile is None:
        # Every organization has a profile, even if nobody has filled it in yet.
        return CompanyProfileResponse(organization_id=ctx.organization_id)
    return profile


@router.put("/profile", response_model=CompanyProfileResponse)
async def update_profile(
    payload: CompanyProfileUpdate,
    ctx: OrganizationContext = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    data = payload.model_dump(mode="json")
    profile = await _get_profile(db, ctx)
    if profile is None:
        profile = CompanyProfile(organization_id=ctx.organization_id)
        db.add(profile)
    for field, value in data.items():
        setattr(profile, field, value)
    profile.updated_by_user_id = ctx.user.id
    await db.flush()
    await db.refresh(profile)
    await record_audit(db, ctx, "company_profile.updated", "company_profile", profile.id,
                       {"values": len(data["values"]), "guidelines": len(data["interview_guidelines"])})
    return profile


# ---------------------------------------------------------------------------
# Interview plans
# ---------------------------------------------------------------------------


@router.post("/jobs/{job_id}/plan/generate", response_model=InterviewPlanResponse)
async def generate_job_plan(
    job_id: uuid.UUID,
    ctx: OrganizationContext = Depends(require_recruiter),
    db: AsyncSession = Depends(get_db),
    generator: PlanGenerator = Depends(get_plan_generator),
):
    """Draft (or redraft) the job's interview plan. The result always needs approval."""
    job = await _get_job(db, ctx, job_id)
    profile = await _get_profile(db, ctx)
    content = await generate_plan(generator, job, profile)

    plan = await _get_plan(db, ctx, job_id)
    if plan is None:
        plan = InterviewPlan(organization_id=ctx.organization_id, job_id=job.id, version=1)
        db.add(plan)
    else:
        plan.version += 1
    for field, value in plan_snapshot(content).items():
        setattr(plan, field, value)
    plan.status = PlanStatus.DRAFT.value
    plan.generated_by_model = generator.model_name
    plan.approved_by_user_id = None
    plan.approved_at = None
    await db.flush()
    await db.refresh(plan)
    await record_audit(db, ctx, "interview_plan.generated", "interview_plan", plan.id,
                       {"job_id": str(job.id), "version": plan.version, "model": generator.model_name})
    return plan


@router.get("/jobs/{job_id}/plan", response_model=InterviewPlanResponse)
async def get_job_plan(
    job_id: uuid.UUID,
    ctx: OrganizationContext = Depends(require_viewer),
    db: AsyncSession = Depends(get_db),
):
    await _get_job(db, ctx, job_id)
    plan = await _get_plan(db, ctx, job_id)
    if plan is None:
        raise NotFoundError("This job has no interview plan yet")
    return plan


@router.put("/jobs/{job_id}/plan", response_model=InterviewPlanResponse)
async def update_job_plan(
    job_id: uuid.UUID,
    payload: PlanContent,
    ctx: OrganizationContext = Depends(require_recruiter),
    db: AsyncSession = Depends(get_db),
):
    """Replace the plan with a recruiter's edit. Edits go back to draft for re-approval."""
    job = await _get_job(db, ctx, job_id)
    check_grounding(payload, job, await _get_profile(db, ctx))
    plan = await _get_plan(db, ctx, job_id)
    if plan is None:
        raise NotFoundError("This job has no interview plan yet", "Generate one first")

    for field, value in plan_snapshot(payload).items():
        setattr(plan, field, value)
    plan.version += 1
    plan.status = PlanStatus.DRAFT.value
    plan.approved_by_user_id = None
    plan.approved_at = None
    await db.flush()
    await db.refresh(plan)
    await record_audit(db, ctx, "interview_plan.updated", "interview_plan", plan.id,
                       {"job_id": str(job.id), "version": plan.version})
    return plan


@router.post("/jobs/{job_id}/plan/approve", response_model=InterviewPlanResponse)
async def approve_job_plan(
    job_id: uuid.UUID,
    ctx: OrganizationContext = Depends(require_recruiter),
    db: AsyncSession = Depends(get_db),
):
    """A person signs off on the plan before any candidate is interviewed with it."""
    await _get_job(db, ctx, job_id)
    plan = await _get_plan(db, ctx, job_id)
    if plan is None:
        raise NotFoundError("This job has no interview plan yet")
    if plan.status == PlanStatus.APPROVED.value:
        raise ConflictError("Plan already approved", f"Version {plan.version} is already approved")

    plan.status = PlanStatus.APPROVED.value
    plan.approved_by_user_id = ctx.user.id
    plan.approved_at = datetime.now(timezone.utc)
    await db.flush()
    await db.refresh(plan)
    await record_audit(db, ctx, "interview_plan.approved", "interview_plan", plan.id,
                       {"job_id": str(job_id), "version": plan.version})
    return plan
