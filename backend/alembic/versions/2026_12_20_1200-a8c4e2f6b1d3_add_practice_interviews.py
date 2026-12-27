"""Add practice interviews (a plan being run, turn by turn)

``practice_interviews`` holds a copy of the plan, where the conversation is,
and the feedback; ``practice_interview_turns`` holds every question asked and
answer given, saved as it happens. Both are private to their owner: row-level
security, forced for the table owner too, keyed on app_current_user_id().

Revision ID: a8c4e2f6b1d3
Revises: f7a3d5b9c2e1
Create Date: 2026-12-20 12:00:00
"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "a8c4e2f6b1d3"
down_revision = "f7a3d5b9c2e1"
branch_labels = None
depends_on = None

CURRENT_USER = "app_current_user_id()"
TABLES = ("practice_interviews", "practice_interview_turns")


def upgrade() -> None:
    op.create_table(
        "practice_interviews",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("user_id", sa.UUID(), nullable=False),
        sa.Column("plan_id", sa.UUID(), nullable=True),
        sa.Column("credential_id", sa.UUID(), nullable=True),
        sa.Column("role_title", sa.String(200), nullable=False),
        sa.Column("company", sa.String(200), nullable=True),
        sa.Column("duration_minutes", sa.Integer(), nullable=False),
        sa.Column("competencies", postgresql.JSONB(), nullable=False, server_default="[]"),
        sa.Column("questions", postgresql.JSONB(), nullable=False, server_default="[]"),
        sa.Column("status", sa.String(20), nullable=False, server_default="in_progress"),
        sa.Column("ended_reason", sa.String(20), nullable=True),
        sa.Column("finished_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("question_index", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("extra_turns", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("feedback", postgresql.JSONB(), nullable=True),
        sa.Column("overall_score", sa.Float(), nullable=True),
        sa.Column("provider", sa.String(32), nullable=True),
        sa.Column("model", sa.String(200), nullable=True),
        sa.Column("input_tokens", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("output_tokens", sa.Integer(), nullable=False, server_default="0"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["plan_id"], ["practice_plans.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["credential_id"], ["ai_credentials.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
        sa.CheckConstraint(
            "status IN ('in_progress', 'finished', 'scored')", name="ck_practice_interview_status"
        ),
    )
    op.create_index("ix_practice_interviews_user_id", "practice_interviews", ["user_id"])
    op.create_index("ix_practice_interviews_plan_id", "practice_interviews", ["plan_id"])

    op.create_table(
        "practice_interview_turns",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("interview_id", sa.UUID(), nullable=False),
        sa.Column("user_id", sa.UUID(), nullable=False),
        sa.Column("seq", sa.Integer(), nullable=False),
        sa.Column("question_id", sa.String(32), nullable=True),
        sa.Column("kind", sa.String(16), nullable=False),
        sa.Column("ai_text", sa.Text(), nullable=False),
        sa.Column("answer", sa.Text(), nullable=True),
        sa.Column("answer_source", sa.String(10), nullable=True),
        sa.Column("asked_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("answered_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(["interview_id"], ["practice_interviews.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("interview_id", "seq", name="uq_practice_turn_seq"),
    )
    op.create_index("ix_practice_interview_turns_interview_id", "practice_interview_turns", ["interview_id"])

    for table in TABLES:
        op.execute(f"ALTER TABLE {table} ENABLE ROW LEVEL SECURITY")
        op.execute(f"ALTER TABLE {table} FORCE ROW LEVEL SECURITY")
        op.execute(
            f"CREATE POLICY {table}_owner_only ON {table} FOR ALL "
            f"USING (user_id = {CURRENT_USER}) WITH CHECK (user_id = {CURRENT_USER})"
        )


def downgrade() -> None:
    for table in reversed(TABLES):
        op.execute(f"DROP POLICY IF EXISTS {table}_owner_only ON {table}")
    op.drop_index("ix_practice_interview_turns_interview_id", table_name="practice_interview_turns")
    op.drop_table("practice_interview_turns")
    op.drop_index("ix_practice_interviews_plan_id", table_name="practice_interviews")
    op.drop_index("ix_practice_interviews_user_id", table_name="practice_interviews")
    op.drop_table("practice_interviews")
