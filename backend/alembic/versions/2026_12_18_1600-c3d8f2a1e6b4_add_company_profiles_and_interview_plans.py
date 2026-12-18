"""Add company profiles and interview plans

A company profile holds what an organization is like (values, interview
guidelines, tone) and is reused for every role. An interview plan is the
structured interview for one job, drafted by the AI and approved by a person.

Both tables follow the tenant model from b7c1e9a4d2f3: row-level security,
forced for the table owner too, keyed on app_current_organization_id().

Revision ID: c3d8f2a1e6b4
Revises: b7c1e9a4d2f3
Create Date: 2026-12-18 16:00:00
"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "c3d8f2a1e6b4"
down_revision = "b7c1e9a4d2f3"
branch_labels = None
depends_on = None

CURRENT_ORG = "app_current_organization_id()"
TABLES = ["company_profiles", "interview_plans"]


def _base_columns():
    return [
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    ]


def upgrade() -> None:
    op.create_table(
        "company_profiles",
        *_base_columns(),
        sa.Column("organization_id", sa.UUID(), nullable=False),
        sa.Column("about", sa.Text(), nullable=False, server_default=""),
        sa.Column("values", postgresql.JSONB(), nullable=False, server_default="[]"),
        sa.Column("interview_guidelines", postgresql.JSONB(), nullable=False, server_default="[]"),
        sa.Column("interview_tone", sa.String(50), nullable=False, server_default="warm"),
        sa.Column("updated_by_user_id", sa.UUID(), nullable=True),
        sa.ForeignKeyConstraint(["organization_id"], ["organizations.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["updated_by_user_id"], ["users.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("organization_id", name="uq_company_profile_org"),
    )

    op.create_table(
        "interview_plans",
        *_base_columns(),
        sa.Column("organization_id", sa.UUID(), nullable=False),
        sa.Column("job_id", sa.UUID(), nullable=False),
        sa.Column("status", sa.String(20), nullable=False, server_default="draft"),
        sa.Column("duration_minutes", sa.Integer(), nullable=False, server_default="30"),
        sa.Column("competencies", postgresql.JSONB(), nullable=False, server_default="[]"),
        sa.Column("questions", postgresql.JSONB(), nullable=False, server_default="[]"),
        sa.Column("version", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("generated_by_model", sa.String(100), nullable=True),
        sa.Column("approved_by_user_id", sa.UUID(), nullable=True),
        sa.Column("approved_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.ForeignKeyConstraint(["organization_id"], ["organizations.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["job_id"], ["jobs.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["approved_by_user_id"], ["users.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("job_id", name="uq_interview_plan_job"),
        sa.CheckConstraint("status IN ('draft', 'approved')", name="ck_interview_plan_status"),
    )
    op.create_index("idx_interview_plan_org", "interview_plans", ["organization_id"])

    for table in TABLES:
        op.execute(f"ALTER TABLE {table} ENABLE ROW LEVEL SECURITY")
        op.execute(f"ALTER TABLE {table} FORCE ROW LEVEL SECURITY")
        op.execute(
            f"CREATE POLICY {table}_tenant_isolation ON {table} FOR ALL "
            f"USING (organization_id = {CURRENT_ORG}) WITH CHECK (organization_id = {CURRENT_ORG})"
        )


def downgrade() -> None:
    for table in TABLES:
        op.execute(f"DROP POLICY IF EXISTS {table}_tenant_isolation ON {table}")
    op.drop_index("idx_interview_plan_org", table_name="interview_plans")
    op.drop_table("interview_plans")
    op.drop_table("company_profiles")
