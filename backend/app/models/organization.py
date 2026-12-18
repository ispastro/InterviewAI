import uuid
from enum import Enum
from typing import List

from sqlalchemy import Boolean, ForeignKey, Index, String, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class MembershipRole(str, Enum):
    """Roles within an organization, from most to least privileged."""

    OWNER = "owner"          # Full control, including members and billing
    ADMIN = "admin"          # Manage members, jobs and candidates
    RECRUITER = "recruiter"  # Manage jobs and candidates
    VIEWER = "viewer"        # Read-only (e.g. hiring managers reviewing results)


ROLE_RANK = {
    MembershipRole.VIEWER: 0,
    MembershipRole.RECRUITER: 1,
    MembershipRole.ADMIN: 2,
    MembershipRole.OWNER: 3,
}


class Organization(Base):
    """A company that uses the product to interview its candidates."""

    __tablename__ = "organizations"

    name: Mapped[str] = mapped_column(String(255), nullable=False)
    slug: Mapped[str] = mapped_column(String(63), nullable=False, unique=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    memberships: Mapped[List["Membership"]] = relationship(
        "Membership", back_populates="organization", cascade="all, delete-orphan", lazy="select"
    )


class Membership(Base):
    """A user's role in an organization."""

    __tablename__ = "memberships"

    organization_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    role: Mapped[str] = mapped_column(String(20), nullable=False)

    organization: Mapped["Organization"] = relationship("Organization", back_populates="memberships")
    user: Mapped["User"] = relationship("User", lazy="joined")

    __table_args__ = (
        UniqueConstraint("organization_id", "user_id", name="uq_membership_org_user"),
        Index("idx_membership_user", "user_id"),
    )

    @property
    def role_enum(self) -> MembershipRole:
        return MembershipRole(self.role)

    def has_at_least(self, role: MembershipRole) -> bool:
        return ROLE_RANK[self.role_enum] >= ROLE_RANK[role]
