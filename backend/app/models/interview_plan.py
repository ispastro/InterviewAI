import uuid
from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional

from sqlalchemy import DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base
from app.models.job import JSONType


class CompanyProfile(Base):
    """What a company is like: written once, reused for every role it hires for.

    The interview plan for each job combines the job's requirements with this
    profile, so interviews reflect both the role and the company.
    """

    __tablename__ = "company_profiles"

    organization_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False, unique=True
    )
    about: Mapped[str] = mapped_column(Text, nullable=False, default="")
    # [{"name": "Ownership", "description": "We finish what we start..."}]
    values: Mapped[List[Dict[str, str]]] = mapped_column(JSONType, nullable=False, default=list)
    # Things every interview at this company should respect, e.g. "No trick questions".
    interview_guidelines: Mapped[List[str]] = mapped_column(JSONType, nullable=False, default=list)
    interview_tone: Mapped[str] = mapped_column(String(50), nullable=False, default="warm")
    updated_by_user_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )


class PlanStatus(str, Enum):
    DRAFT = "draft"
    APPROVED = "approved"


class InterviewPlan(Base):
    """The structured interview for one job: competencies, rubric and questions.

    The AI drafts it from the job and the company profile; a recruiter reviews,
    edits and approves it. Every candidate for the job gets the same plan.
    """

    __tablename__ = "interview_plans"

    organization_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False
    )
    job_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("jobs.id", ondelete="CASCADE"), nullable=False, unique=True
    )
    status: Mapped[str] = mapped_column(String(20), nullable=False, default=PlanStatus.DRAFT.value)
    duration_minutes: Mapped[int] = mapped_column(Integer, nullable=False, default=30)
    # Shapes are validated by app.modules.interview_plans.schemas before they are stored.
    competencies: Mapped[List[Dict[str, Any]]] = mapped_column(JSONType, nullable=False, default=list)
    questions: Mapped[List[Dict[str, Any]]] = mapped_column(JSONType, nullable=False, default=list)
    # Bumped on every regenerate or edit, so reviews can tell which plan a candidate got.
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    generated_by_model: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    approved_by_user_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    approved_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
