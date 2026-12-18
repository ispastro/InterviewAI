"""Add AI credentials (bring your own key)

Each row is one AI provider key a user brought, encrypted at rest, with the
models they chose and whether it still works. Rows are private to their
owner: row-level security, forced for the table owner too, keyed on
app_current_user_id().

Revision ID: d4e9a7c2b815
Revises: c3d8f2a1e6b4
Create Date: 2026-12-18 18:00:00
"""

import sqlalchemy as sa
from alembic import op

revision = "d4e9a7c2b815"
down_revision = "c3d8f2a1e6b4"
branch_labels = None
depends_on = None

CURRENT_USER = "app_current_user_id()"


def upgrade() -> None:
    op.create_table(
        "ai_credentials",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("user_id", sa.UUID(), nullable=False),
        sa.Column("provider", sa.String(32), nullable=False),
        sa.Column("base_url", sa.String(500), nullable=False),
        sa.Column("model", sa.String(200), nullable=False),
        sa.Column("analysis_model", sa.String(200), nullable=True),
        sa.Column("encrypted_key", sa.Text(), nullable=False),
        sa.Column("key_hint", sa.String(8), nullable=False, server_default=""),
        sa.Column("is_default", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("status", sa.String(20), nullable=False, server_default="active"),
        sa.Column("last_error", sa.String(300), nullable=True),
        sa.Column("last_validated_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("user_id", "provider", "base_url", name="uq_ai_credential_user_provider_url"),
        sa.CheckConstraint(
            "status IN ('active', 'invalid_key', 'no_credit', 'model_unavailable', 'needs_reentry')",
            name="ck_ai_credential_status",
        ),
    )
    op.create_index("ix_ai_credentials_user_id", "ai_credentials", ["user_id"])
    # At most one default key per user.
    op.create_index(
        "uq_ai_credential_one_default",
        "ai_credentials",
        ["user_id"],
        unique=True,
        postgresql_where=sa.text("is_default"),
    )

    op.execute("ALTER TABLE ai_credentials ENABLE ROW LEVEL SECURITY")
    op.execute("ALTER TABLE ai_credentials FORCE ROW LEVEL SECURITY")
    op.execute(
        "CREATE POLICY ai_credentials_owner_only ON ai_credentials FOR ALL "
        f"USING (user_id = {CURRENT_USER}) WITH CHECK (user_id = {CURRENT_USER})"
    )


def downgrade() -> None:
    op.execute("DROP POLICY IF EXISTS ai_credentials_owner_only ON ai_credentials")
    op.drop_index("uq_ai_credential_one_default", table_name="ai_credentials")
    op.drop_index("ix_ai_credentials_user_id", table_name="ai_credentials")
    op.drop_table("ai_credentials")
