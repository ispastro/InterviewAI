import uuid
from typing import List, Optional

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import NotFoundError
from app.database import get_db
from app.models import Job, JobStatus
from app.modules.jobs.schemas import JobCreate, JobResponse, JobUpdate
from app.modules.organizations.audit import record_audit
from app.modules.organizations.dependencies import (
    OrganizationContext,
    require_recruiter,
    require_viewer,
)

router = APIRouter(prefix="/api/organizations/{organization_id}/jobs", tags=["Jobs"])


async def _get_job(db: AsyncSession, ctx: OrganizationContext, job_id: uuid.UUID) -> Job:
    # The organization filter repeats what RLS enforces, so the query is
    # correct on its own and can use the (organization_id, status) index.
    result = await db.execute(
        select(Job).where(Job.id == job_id, Job.organization_id == ctx.organization_id)
    )
    job = result.scalar_one_or_none()
    if job is None:
        raise NotFoundError("Job not found")
    return job


@router.post("", response_model=JobResponse, status_code=status.HTTP_201_CREATED)
async def create_job(
    payload: JobCreate,
    ctx: OrganizationContext = Depends(require_recruiter),
    db: AsyncSession = Depends(get_db),
):
    data = payload.model_dump()
    data["status"] = payload.status.value
    job = Job(organization_id=ctx.organization_id, created_by_user_id=ctx.user.id, **data)
    db.add(job)
    await db.flush()
    await record_audit(db, ctx, "job.created", "job", job.id, {"title": job.title})
    return job


@router.get("", response_model=List[JobResponse])
async def list_jobs(
    status_filter: Optional[JobStatus] = Query(None, alias="status"),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    ctx: OrganizationContext = Depends(require_viewer),
    db: AsyncSession = Depends(get_db),
):
    query = select(Job).where(Job.organization_id == ctx.organization_id)
    if status_filter is not None:
        query = query.where(Job.status == status_filter.value)
    result = await db.execute(query.order_by(Job.created_at.desc()).limit(limit).offset(offset))
    return result.scalars().all()


@router.get("/{job_id}", response_model=JobResponse)
async def get_job(
    job_id: uuid.UUID,
    ctx: OrganizationContext = Depends(require_viewer),
    db: AsyncSession = Depends(get_db),
):
    return await _get_job(db, ctx, job_id)


@router.patch("/{job_id}", response_model=JobResponse)
async def update_job(
    job_id: uuid.UUID,
    payload: JobUpdate,
    ctx: OrganizationContext = Depends(require_recruiter),
    db: AsyncSession = Depends(get_db),
):
    job = await _get_job(db, ctx, job_id)
    changes = payload.model_dump(exclude_unset=True)
    if "status" in changes and changes["status"] is not None:
        changes["status"] = changes["status"].value
    for field, value in changes.items():
        setattr(job, field, value)
    await db.flush()
    await db.refresh(job)
    await record_audit(db, ctx, "job.updated", "job", job.id, {"fields": sorted(changes)})
    return job
