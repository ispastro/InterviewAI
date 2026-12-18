"""Add multi-tenancy: organizations, memberships, jobs, candidates, audit log, RLS

Revision ID: b7c1e9a4d2f3
Revises: 45407303f5dd
Create Date: 2026-12-18 12:00:00+00:00

Row-level security
------------------
Tenant tables are protected by Postgres RLS. The application sets two
transaction-local settings per request (see app/core/tenancy.py):

    app.current_user_id          the authenticated user
    app.current_organization_id  the organization being accessed (optional)

FORCE ROW LEVEL SECURITY makes the policies apply to the table owner too.
Superusers always bypass RLS, so the application must connect as a
non-superuser role (see backend/db/init/01-create-app-role.sh).
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "b7c1e9a4d2f3"
down_revision = "45407303f5dd"
branch_labels = None
depends_on = None

CURRENT_USER = "app_current_user_id()"
CURRENT_ORG = "app_current_organization_id()"

# table -> list of (policy name, command, USING expr, WITH CHECK expr)
POLICIES = {
    "organizations": [
        (
            "organizations_select", "SELECT",
            f"id = {CURRENT_ORG} OR EXISTS (SELECT 1 FROM memberships m "
            f"WHERE m.organization_id = organizations.id AND m.user_id = {CURRENT_USER})",
            None,
        ),
        ("organizations_insert", "INSERT", None, f"id = {CURRENT_ORG}"),
        ("organizations_update", "UPDATE", f"id = {CURRENT_ORG}", f"id = {CURRENT_ORG}"),
    ],
    "memberships": [
        (
            "memberships_select", "SELECT",
            f"organization_id = {CURRENT_ORG} OR user_id = {CURRENT_USER}",
            None,
        ),
        ("memberships_insert", "INSERT", None, f"organization_id = {CURRENT_ORG}"),
        ("memberships_update", "UPDATE", f"organization_id = {CURRENT_ORG}", f"organization_id = {CURRENT_ORG}"),
        ("memberships_delete", "DELETE", f"organization_id = {CURRENT_ORG}", None),
    ],
    "jobs": [
        ("jobs_tenant_isolation", "ALL", f"organization_id = {CURRENT_ORG}", f"organization_id = {CURRENT_ORG}"),
    ],
    "candidates": [
        ("candidates_tenant_isolation", "ALL", f"organization_id = {CURRENT_ORG}", f"organization_id = {CURRENT_ORG}"),
    ],
    # Append-only: no UPDATE or DELETE policy, so those affect zero rows.
    "audit_logs": [
        ("audit_logs_select", "SELECT", f"organization_id = {CURRENT_ORG}", None),
        ("audit_logs_insert", "INSERT", None, f"organization_id = {CURRENT_ORG}"),
    ],
    # Practice interviews (no organization) are visible only to their owner.
    "interviews": [
        (
            "interviews_access", "ALL",
            f"(organization_id IS NULL AND user_id = {CURRENT_USER}) OR organization_id = {CURRENT_ORG}",
            f"(organization_id IS NULL AND user_id = {CURRENT_USER}) OR organization_id = {CURRENT_ORG}",
        ),
    ],
    # Turns and feedback inherit access from their interview.
    "turns": [
        (
            "turns_access", "ALL",
            "EXISTS (SELECT 1 FROM interviews i WHERE i.id = turns.interview_id)",
            "EXISTS (SELECT 1 FROM interviews i WHERE i.id = turns.interview_id)",
        ),
    ],
    "feedback": [
        (
            "feedback_access", "ALL",
            "EXISTS (SELECT 1 FROM interviews i WHERE i.id = feedback.interview_id)",
            "EXISTS (SELECT 1 FROM interviews i WHERE i.id = feedback.interview_id)",
        ),
    ],
}


def _timestamps():
    return [
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    ]


def upgrade() -> None:
    op.create_table(
        "organizations",
        sa.Column("name", sa.String(255), nullable=False),
        sa.Column("slug", sa.String(63), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        *_timestamps(),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("slug", name="uq_organizations_slug"),
    )

    op.create_table(
        "memberships",
        sa.Column("organization_id", sa.UUID(), nullable=False),
        sa.Column("user_id", sa.UUID(), nullable=False),
        sa.Column("role", sa.String(20), nullable=False),
        *_timestamps(),
        sa.PrimaryKeyConstraint("id"),
        sa.ForeignKeyConstraint(["organization_id"], ["organizations.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.UniqueConstraint("organization_id", "user_id", name="uq_membership_org_user"),
        sa.CheckConstraint("role IN ('owner', 'admin', 'recruiter', 'viewer')", name="ck_membership_role"),
    )
    op.create_index("idx_membership_user", "memberships", ["user_id"])

    op.create_table(
        "jobs",
        sa.Column("organization_id", sa.UUID(), nullable=False),
        sa.Column("title", sa.String(255), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("requirements", postgresql.JSONB(), nullable=False, server_default=sa.text("'[]'::jsonb")),
        sa.Column("culture_values", postgresql.JSONB(), nullable=False, server_default=sa.text("'[]'::jsonb")),
        sa.Column("location", sa.String(255), nullable=True),
        sa.Column("employment_type", sa.String(50), nullable=True),
        sa.Column("status", sa.String(20), nullable=False, server_default="draft"),
        sa.Column("created_by_user_id", sa.UUID(), nullable=True),
        *_timestamps(),
        sa.PrimaryKeyConstraint("id"),
        sa.ForeignKeyConstraint(["organization_id"], ["organizations.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["created_by_user_id"], ["users.id"], ondelete="SET NULL"),
        sa.CheckConstraint("status IN ('draft', 'open', 'closed')", name="ck_job_status"),
    )
    op.create_index("idx_job_org_status", "jobs", ["organization_id", "status"])

    op.create_table(
        "candidates",
        sa.Column("organization_id", sa.UUID(), nullable=False),
        sa.Column("full_name", sa.String(255), nullable=False),
        sa.Column("email", sa.String(255), nullable=False),
        sa.Column("phone", sa.String(50), nullable=True),
        sa.Column("created_by_user_id", sa.UUID(), nullable=True),
        *_timestamps(),
        sa.PrimaryKeyConstraint("id"),
        sa.ForeignKeyConstraint(["organization_id"], ["organizations.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["created_by_user_id"], ["users.id"], ondelete="SET NULL"),
        sa.UniqueConstraint("organization_id", "email", name="uq_candidate_org_email"),
    )
    op.create_index("idx_candidate_org", "candidates", ["organization_id"])

    op.create_table(
        "audit_logs",
        sa.Column("organization_id", sa.UUID(), nullable=False),
        sa.Column("actor_user_id", sa.UUID(), nullable=True),
        sa.Column("action", sa.String(100), nullable=False),
        sa.Column("entity_type", sa.String(50), nullable=False),
        sa.Column("entity_id", sa.UUID(), nullable=True),
        sa.Column("details", postgresql.JSONB(), nullable=False, server_default=sa.text("'{}'::jsonb")),
        *_timestamps(),
        sa.PrimaryKeyConstraint("id"),
        sa.ForeignKeyConstraint(["organization_id"], ["organizations.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["actor_user_id"], ["users.id"], ondelete="SET NULL"),
    )
    op.create_index("idx_audit_org_created", "audit_logs", ["organization_id", "created_at"])

    op.add_column("interviews", sa.Column("organization_id", sa.UUID(), nullable=True))
    op.add_column("interviews", sa.Column("job_id", sa.UUID(), nullable=True))
    op.add_column("interviews", sa.Column("candidate_id", sa.UUID(), nullable=True))
    op.create_foreign_key("fk_interviews_organization", "interviews", "organizations",
                          ["organization_id"], ["id"], ondelete="CASCADE")
    op.create_foreign_key("fk_interviews_job", "interviews", "jobs", ["job_id"], ["id"], ondelete="SET NULL")
    op.create_foreign_key("fk_interviews_candidate", "interviews", "candidates",
                          ["candidate_id"], ["id"], ondelete="SET NULL")
    op.create_index("idx_interview_org_job", "interviews", ["organization_id", "job_id"])
    op.create_index("idx_interview_candidate", "interviews", ["candidate_id"])

    # Helpers read by the policies. An unset setting reads as '' -> NULL -> no access.
    op.execute(
        """
        CREATE FUNCTION app_current_user_id() RETURNS uuid
        LANGUAGE sql STABLE AS
        $$ SELECT NULLIF(current_setting('app.current_user_id', true), '')::uuid $$
        """
    )
    op.execute(
        """
        CREATE FUNCTION app_current_organization_id() RETURNS uuid
        LANGUAGE sql STABLE AS
        $$ SELECT NULLIF(current_setting('app.current_organization_id', true), '')::uuid $$
        """
    )

    for table, policies in POLICIES.items():
        op.execute(f"ALTER TABLE {table} ENABLE ROW LEVEL SECURITY")
        op.execute(f"ALTER TABLE {table} FORCE ROW LEVEL SECURITY")
        for name, command, using, check in policies:
            sql = f"CREATE POLICY {name} ON {table} FOR {command}"
            if using:
                sql += f" USING ({using})"
            if check:
                sql += f" WITH CHECK ({check})"
            op.execute(sql)


def downgrade() -> None:
    for table, policies in POLICIES.items():
        for name, *_ in policies:
            op.execute(f"DROP POLICY IF EXISTS {name} ON {table}")
        op.execute(f"ALTER TABLE {table} NO FORCE ROW LEVEL SECURITY")
        op.execute(f"ALTER TABLE {table} DISABLE ROW LEVEL SECURITY")

    op.execute("DROP FUNCTION IF EXISTS app_current_organization_id()")
    op.execute("DROP FUNCTION IF EXISTS app_current_user_id()")

    op.drop_index("idx_interview_candidate", table_name="interviews")
    op.drop_index("idx_interview_org_job", table_name="interviews")
    op.drop_constraint("fk_interviews_candidate", "interviews", type_="foreignkey")
    op.drop_constraint("fk_interviews_job", "interviews", type_="foreignkey")
    op.drop_constraint("fk_interviews_organization", "interviews", type_="foreignkey")
    op.drop_column("interviews", "candidate_id")
    op.drop_column("interviews", "job_id")
    op.drop_column("interviews", "organization_id")

    op.drop_index("idx_audit_org_created", table_name="audit_logs")
    op.drop_table("audit_logs")
    op.drop_index("idx_candidate_org", table_name="candidates")
    op.drop_table("candidates")
    op.drop_index("idx_job_org_status", table_name="jobs")
    op.drop_table("jobs")
    op.drop_index("idx_membership_user", table_name="memberships")
    op.drop_table("memberships")
    op.drop_table("organizations")
