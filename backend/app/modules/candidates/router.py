import uuid
from typing import List, Optional

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import ConflictError, NotFoundError
from app.database import get_db
from app.models import Candidate
from app.modules.candidates.schemas import CandidateCreate, CandidateResponse
from app.modules.organizations.audit import record_audit
from app.modules.organizations.dependencies import (
    OrganizationContext,
    require_recruiter,
    require_viewer,
)

router = APIRouter(prefix="/api/organizations/{organization_id}/candidates", tags=["Candidates"])


@router.post("", response_model=CandidateResponse, status_code=status.HTTP_201_CREATED)
async def create_candidate(
    payload: CandidateCreate,
    ctx: OrganizationContext = Depends(require_recruiter),
    db: AsyncSession = Depends(get_db),
):
    existing = await db.execute(
        select(Candidate.id).where(
            Candidate.organization_id == ctx.organization_id, Candidate.email == payload.email
        )
    )
    if existing.first() is not None:
        raise ConflictError("A candidate with this email already exists")

    candidate = Candidate(organization_id=ctx.organization_id, created_by_user_id=ctx.user.id,
                          **payload.model_dump())
    db.add(candidate)
    try:
        await db.flush()
    except IntegrityError:
        raise ConflictError("A candidate with this email already exists")
    # No personal data in the audit trail: the entity id is enough to trace it.
    await record_audit(db, ctx, "candidate.created", "candidate", candidate.id)
    return candidate


@router.get("", response_model=List[CandidateResponse])
async def list_candidates(
    search: Optional[str] = Query(None, min_length=1, max_length=100,
                                  description="Case-insensitive match on name or email"),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    ctx: OrganizationContext = Depends(require_viewer),
    db: AsyncSession = Depends(get_db),
):
    query = select(Candidate).where(Candidate.organization_id == ctx.organization_id)
    if search:
        escaped = search.strip().replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
        pattern = f"%{escaped}%"
        query = query.where(
            Candidate.full_name.ilike(pattern, escape="\\") | Candidate.email.ilike(pattern, escape="\\")
        )
    result = await db.execute(query.order_by(Candidate.created_at.desc()).limit(limit).offset(offset))
    return result.scalars().all()


@router.get("/{candidate_id}", response_model=CandidateResponse)
async def get_candidate(
    candidate_id: uuid.UUID,
    ctx: OrganizationContext = Depends(require_viewer),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Candidate).where(
            Candidate.id == candidate_id, Candidate.organization_id == ctx.organization_id
        )
    )
    candidate = result.scalar_one_or_none()
    if candidate is None:
        raise NotFoundError("Candidate not found")
    return candidate
