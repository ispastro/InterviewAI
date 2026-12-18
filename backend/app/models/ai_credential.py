import uuid
from datetime import datetime
from typing import Optional

from sqlalchemy import Boolean, DateTime, ForeignKey, Index, String, Text, UniqueConstraint, text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class AICredential(Base):
    """An AI provider key a user brought, with the model they chose.

    The key is stored encrypted (see app.core.crypto) and never returned by the
    API; only ``key_hint`` (its last four characters) is. Rows are private to
    their owner through row-level security on ``user_id``.
    """

    __tablename__ = "ai_credentials"
    __table_args__ = (
        UniqueConstraint("user_id", "provider", "base_url", name="uq_ai_credential_user_provider_url"),
        # At most one default key per user.
        Index(
            "uq_ai_credential_one_default",
            "user_id",
            unique=True,
            postgresql_where=text("is_default"),
            sqlite_where=text("is_default"),
        ),
    )

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    provider: Mapped[str] = mapped_column(String(32), nullable=False)
    # Always the effective URL (the provider's default when the user gave none),
    # so the unique constraint above holds without NULL special cases.
    base_url: Mapped[str] = mapped_column(String(500), nullable=False)
    model: Mapped[str] = mapped_column(String(200), nullable=False)
    encrypted_key: Mapped[str] = mapped_column(Text, nullable=False)
    key_hint: Mapped[str] = mapped_column(String(8), nullable=False, default="")
    is_default: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    last_validated_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
