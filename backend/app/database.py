import uuid
from datetime import datetime, timezone
from typing import AsyncGenerator

from sqlalchemy import DateTime, event, text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column

from app.config import settings

# Heroku sets DATABASE_URL with postgres:// prefix, convert to postgresql+asyncpg://
db_url = settings.DATABASE_URL
if db_url.startswith("postgres://"):
    db_url = db_url.replace("postgres://", "postgresql+asyncpg://", 1)

is_sqlite = db_url.startswith("sqlite")

if is_sqlite:
    engine = create_async_engine(db_url, echo=settings.database_echo, future=True)
else:
    engine = create_async_engine(
        db_url,
        pool_size=10,
        max_overflow=20,
        pool_pre_ping=True,
        pool_recycle=3600,
        pool_timeout=30,
        echo=settings.database_echo,
        future=True,
    )

class TenantSession(Session):
    """Session that carries the current user and organization.

    The values live in ``session.info`` and are applied to Postgres at the
    start of every transaction (see ``_apply_tenant_context``), so row-level
    security policies see them even after a mid-request commit.
    """


# Keys in session.info and the matching Postgres settings read by RLS policies.
TENANT_SETTINGS = {
    "tenant_user_id": "app.current_user_id",
    "tenant_organization_id": "app.current_organization_id",
}


def apply_tenant_settings(connection, info: dict) -> None:
    """Set the RLS context for the current transaction (transaction-local)."""
    if connection.dialect.name != "postgresql":
        return
    for info_key, setting in TENANT_SETTINGS.items():
        value = info.get(info_key)
        connection.execute(
            text("SELECT set_config(:setting, :value, true)"),
            {"setting": setting, "value": str(value) if value else ""},
        )


@event.listens_for(TenantSession, "after_begin")
def _apply_tenant_context(session, transaction, connection) -> None:
    apply_tenant_settings(connection, session.info)


def make_sessionmaker(bind: AsyncEngine) -> async_sessionmaker[AsyncSession]:
    return async_sessionmaker(
        bind=bind,
        class_=AsyncSession,
        sync_session_class=TenantSession,
        expire_on_commit=False,
        autoflush=True,
        autocommit=False,
    )


AsyncSessionLocal = make_sessionmaker(engine)


class Base(DeclarativeBase):
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    def __repr__(self) -> str:
        return f"<{self.__class__.__name__}(id={self.id})>"


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    async with AsyncSessionLocal() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()


async def create_tables():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


async def drop_tables():
    if settings.is_production:
        raise RuntimeError("Cannot drop tables in production!")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)


async def check_database_connection():
    try:
        from sqlalchemy import text
        async with AsyncSessionLocal() as session:
            await session.execute(text("SELECT 1"))
        return True
    except Exception as e:
        print(f"Database connection failed: {e}")
        return False


async def startup_database():
    if not await check_database_connection():
        raise RuntimeError("Failed to connect to database")
    print(f"Database connected")


async def shutdown_database():
    await engine.dispose()
