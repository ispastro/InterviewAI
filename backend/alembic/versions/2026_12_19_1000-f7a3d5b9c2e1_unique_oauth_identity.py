"""One account per sign-in identity

Sign in with GitHub finds people by (oauth_provider, oauth_subject), the
GitHub user id. Make that pair unique so two accounts can never claim the same
GitHub user, even if two first-time sign-ins race. Rows without a provider
(older test accounts) are left out of the index.

Revision ID: f7a3d5b9c2e1
Revises: e5f1b3c8a9d2
Create Date: 2026-12-19 10:00:00
"""

from alembic import op

revision = "f7a3d5b9c2e1"
down_revision = "e5f1b3c8a9d2"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(
        "CREATE UNIQUE INDEX uq_users_oauth_identity ON users (oauth_provider, oauth_subject) "
        "WHERE oauth_provider IS NOT NULL"
    )


def downgrade() -> None:
    op.execute("DROP INDEX IF EXISTS uq_users_oauth_identity")
