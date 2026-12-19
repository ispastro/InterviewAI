"""Add practice plans (interview plans made from a pasted job description)

Each row is a plan a developer made from a job posting, with the posting, an
optional CV, what was read from the posting, and the plan itself. Rows are
private to their owner: row-level security, forced for the table owner too,
keyed on app_current_user_id().

Revision ID: e5f1b3c8a9d2
Revises: d4e9a7c2b815
Create Date: 2026-12-18 20:00:00
"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "e5f1b3c8a9d2"
down_revision = "d4e9a7c2b815"
branch_labels = None
depends_on = None

CURRENT_USER = "app_current_user_id()"


def upgrade() -> None:
    op.create_table(
        "practice_plans",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("user_id", sa.UUID(), nullable=False),
        sa.Column("job_description", sa.Text(), nullable=False),
        sa.Column("cv_text", sa.Text(), nullable=True),
        sa.Column("role_title", sa.String(200), nullable=False),
        sa.Column("company", sa.String(200), nullable=True),
        sa.Column("seniority", sa.String(50), nullable=True),
        sa.Column("requirements", postgresql.JSONB(), nullable=False, server_default="[]"),
        sa.Column("culture_values", postgresql.JSONB(), nullable=False, server_default="[]"),
        sa.Column("duration_minutes", sa.Integer(), nullable=False, server_default="30"),
        sa.Column("competencies", postgresql.JSONB(), nullable=False, server_default="[]"),
        sa.Column("questions", postgresql.JSONB(), nullable=False, server_default="[]"),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("version", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("provider", sa.String(32), nullable=False),
        sa.Column("model", sa.String(200), nullable=False),
        sa.Column("input_tokens", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("output_tokens", sa.Integer(), nullable=False, server_default="0"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.CheckConstraint("duration_minutes BETWEEN 10 AND 90", name="ck_practice_plan_duration"),
    )
    op.create_index("ix_practice_plans_user_id", "practice_plans", ["user_id"])

    op.execute("ALTER TABLE practice_plans ENABLE ROW LEVEL SECURITY")
    op.execute("ALTER TABLE practice_plans FORCE ROW LEVEL SECURITY")
    op.execute(
        "CREATE POLICY practice_plans_owner_only ON practice_plans FOR ALL "
        f"USING (user_id = {CURRENT_USER}) WITH CHECK (user_id = {CURRENT_USER})"
    )


def downgrade() -> None:
    op.execute("DROP POLICY IF EXISTS practice_plans_owner_only ON practice_plans")
    op.drop_index("ix_practice_plans_user_id", table_name="practice_plans")
    op.drop_table("practice_plans")
