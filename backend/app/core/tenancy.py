"""Tenant context for Postgres row-level security.

Every request that touches tenant data must call ``set_tenant_context`` once it
knows who the user is (and, for company routes, which organization). The values
are stored on the session and re-applied at the start of each transaction by
``app.database``; RLS policies read them through ``app_current_user_id()`` and
``app_current_organization_id()``.
"""

import uuid
from typing import Optional

from sqlalchemy.ext.asyncio import AsyncSession

from app.database import apply_tenant_settings


async def set_tenant_context(
    db: AsyncSession,
    *,
    user_id: Optional[uuid.UUID],
    organization_id: Optional[uuid.UUID] = None,
) -> None:
    db.info["tenant_user_id"] = user_id
    db.info["tenant_organization_id"] = organization_id
    # Apply to the transaction that is already open (or opens now).
    connection = await db.connection()
    await connection.run_sync(lambda sync_conn: apply_tenant_settings(sync_conn, db.info))


async def set_organization_context(db: AsyncSession, organization_id: Optional[uuid.UUID]) -> None:
    await set_tenant_context(db, user_id=db.info.get("tenant_user_id"), organization_id=organization_id)
