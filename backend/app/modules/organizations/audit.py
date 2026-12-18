import uuid
from typing import Any, Dict, Optional

from sqlalchemy.ext.asyncio import AsyncSession

from app.models import AuditLog
from app.modules.organizations.dependencies import OrganizationContext


async def record_audit(
    db: AsyncSession,
    ctx: OrganizationContext,
    action: str,
    entity_type: str,
    entity_id: Optional[uuid.UUID] = None,
    details: Optional[Dict[str, Any]] = None,
) -> AuditLog:
    """Append an audit entry in the same transaction as the change it records."""
    entry = AuditLog(
        organization_id=ctx.organization_id,
        actor_user_id=ctx.user.id,
        action=action,
        entity_type=entity_type,
        entity_id=entity_id,
        details=details or {},
    )
    db.add(entry)
    await db.flush()
    return entry
