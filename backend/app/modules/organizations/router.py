import re
import secrets
import uuid
from typing import List

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import ConflictError, ForbiddenError, NotFoundError
from app.core.tenancy import set_organization_context
from app.database import get_db
from app.models import AuditLog, Membership, MembershipRole, Organization, User
from app.modules.auth.dependencies import get_current_user
from app.modules.organizations.audit import record_audit
from app.modules.organizations.dependencies import (
    OrganizationContext,
    require_admin,
    require_viewer,
)
from app.modules.organizations.schemas import (
    AuditLogResponse,
    MemberAdd,
    MemberResponse,
    OrganizationCreate,
    OrganizationResponse,
)

router = APIRouter(prefix="/api/organizations", tags=["Organizations"])


def _slug_from_name(name: str) -> str:
    base = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")[:50].strip("-") or "org"
    return f"{base}-{secrets.token_hex(3)}"


def _organization_response(org: Organization, role: str) -> OrganizationResponse:
    return OrganizationResponse.model_validate(org).model_copy(update={"role": MembershipRole(role)})


def _member_response(membership: Membership) -> MemberResponse:
    return MemberResponse(
        user_id=membership.user_id,
        email=membership.user.email,
        name=membership.user.name,
        role=MembershipRole(membership.role),
        joined_at=membership.created_at,
    )


@router.post("", response_model=OrganizationResponse, status_code=status.HTTP_201_CREATED)
async def create_organization(
    payload: OrganizationCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Create an organization. The caller becomes its owner."""
    organization_id = uuid.uuid4()
    # The insert policies only accept rows for the selected organization.
    await set_organization_context(db, organization_id)

    org = Organization(id=organization_id, name=payload.name, slug=payload.slug or _slug_from_name(payload.name))
    owner = Membership(organization_id=organization_id, user_id=current_user.id, role=MembershipRole.OWNER.value)
    db.add_all([org, owner])
    try:
        await db.flush()
    except IntegrityError:
        raise ConflictError("Organization slug already taken", "Choose a different slug")

    ctx = OrganizationContext(organization_id=organization_id, user=current_user, membership=owner)
    await record_audit(db, ctx, "organization.created", "organization", organization_id,
                       {"name": org.name, "slug": org.slug})
    return _organization_response(org, owner.role)


@router.get("", response_model=List[OrganizationResponse])
async def list_my_organizations(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Organizations the caller belongs to, with their role in each."""
    result = await db.execute(
        select(Organization, Membership.role)
        .join(Membership, Membership.organization_id == Organization.id)
        .where(Membership.user_id == current_user.id)
        .order_by(Organization.created_at)
    )
    return [_organization_response(org, role) for org, role in result.all()]


@router.get("/{organization_id}", response_model=OrganizationResponse)
async def get_organization(
    ctx: OrganizationContext = Depends(require_viewer),
    db: AsyncSession = Depends(get_db),
):
    org = await db.get(Organization, ctx.organization_id)
    if org is None:
        raise NotFoundError("Organization not found")
    return _organization_response(org, ctx.membership.role)


@router.get("/{organization_id}/members", response_model=List[MemberResponse])
async def list_members(
    ctx: OrganizationContext = Depends(require_viewer),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Membership)
        .where(Membership.organization_id == ctx.organization_id)
        .order_by(Membership.created_at)
    )
    return [_member_response(m) for m in result.scalars().all()]


@router.post("/{organization_id}/members", response_model=MemberResponse, status_code=status.HTTP_201_CREATED)
async def add_member(
    payload: MemberAdd,
    ctx: OrganizationContext = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    """Add an existing user to the organization (admin or owner)."""
    if payload.role == MembershipRole.OWNER and ctx.role != MembershipRole.OWNER:
        raise ForbiddenError("Insufficient role", "Only owners can add another owner")

    user = (await db.execute(select(User).where(User.email == payload.email))).scalar_one_or_none()
    if user is None or not user.is_active:
        raise NotFoundError("No active account uses that email", "Ask them to sign in once, then add them")

    existing = await db.execute(
        select(Membership.id).where(
            Membership.organization_id == ctx.organization_id, Membership.user_id == user.id
        )
    )
    if existing.first() is not None:
        raise ConflictError("Already a member")

    membership = Membership(organization_id=ctx.organization_id, user_id=user.id, role=payload.role.value)
    db.add(membership)
    try:
        await db.flush()
    except IntegrityError:
        raise ConflictError("Already a member")
    await db.refresh(membership, attribute_names=["user"])

    await record_audit(db, ctx, "member.added", "membership", membership.id,
                       {"user_id": str(user.id), "role": membership.role})
    return _member_response(membership)


@router.get("/{organization_id}/audit-logs", response_model=List[AuditLogResponse])
async def list_audit_logs(
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    ctx: OrganizationContext = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(AuditLog)
        .where(AuditLog.organization_id == ctx.organization_id)
        .order_by(AuditLog.created_at.desc())
        .limit(limit)
        .offset(offset)
    )
    return result.scalars().all()
