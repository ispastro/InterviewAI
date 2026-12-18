"""Access control for organization-scoped routes.

Every company route takes ``organization_id`` in its path and depends on
``require_role(...)``. The dependency checks the caller's membership, then
scopes the database session to that organization so row-level security
only exposes its rows.
"""

import uuid
from dataclasses import dataclass

from fastapi import Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import ForbiddenError, NotFoundError
from app.core.tenancy import set_organization_context
from app.database import get_db
from app.models import Membership, MembershipRole, User
from app.modules.auth.dependencies import get_current_user


@dataclass(frozen=True)
class OrganizationContext:
    organization_id: uuid.UUID
    user: User
    membership: Membership

    @property
    def role(self) -> MembershipRole:
        return self.membership.role_enum


def require_role(minimum: MembershipRole):
    """Dependency factory: the caller must hold at least ``minimum`` in the organization."""

    async def dependency(
        organization_id: uuid.UUID,
        current_user: User = Depends(get_current_user),
        db: AsyncSession = Depends(get_db),
    ) -> OrganizationContext:
        # Visible through the "own memberships" policy before any org is selected.
        result = await db.execute(
            select(Membership).where(
                Membership.organization_id == organization_id,
                Membership.user_id == current_user.id,
            )
        )
        membership = result.scalar_one_or_none()
        if membership is None:
            # Same answer whether the organization exists or not: no probing.
            raise NotFoundError("Organization not found")
        if not membership.has_at_least(minimum):
            raise ForbiddenError(
                "Insufficient role",
                f"This action requires the {minimum.value} role or higher",
            )

        await set_organization_context(db, organization_id)
        return OrganizationContext(organization_id=organization_id, user=current_user, membership=membership)

    return dependency


require_viewer = require_role(MembershipRole.VIEWER)
require_recruiter = require_role(MembershipRole.RECRUITER)
require_admin = require_role(MembershipRole.ADMIN)
require_owner = require_role(MembershipRole.OWNER)
