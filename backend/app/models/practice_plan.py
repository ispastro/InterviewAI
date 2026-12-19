import uuid
from typing import Any, Dict, List, Optional

from sqlalchemy import ForeignKey, Integer, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base
from app.models.job import JSONType


class PracticePlan(Base):
    """An interview plan a developer made from a job description they pasted.

    Personal, not company data: private to its owner through row-level
    security on ``user_id``. The plan columns have the same shape as
    ``InterviewPlan``, so one interview engine can run either.

    ``requirements`` and ``culture_values`` are what was read from the posting
    and found in its text; every competency in the plan traces to one of them.
    """

    __tablename__ = "practice_plans"

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )

    # The source documents, as given.
    job_description: Mapped[str] = mapped_column(Text, nullable=False)
    cv_text: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # What was read from the posting.
    role_title: Mapped[str] = mapped_column(String(200), nullable=False)
    company: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    seniority: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    requirements: Mapped[List[str]] = mapped_column(JSONType, nullable=False, default=list)
    culture_values: Mapped[List[str]] = mapped_column(JSONType, nullable=False, default=list)

    # The plan.
    duration_minutes: Mapped[int] = mapped_column(Integer, nullable=False, default=30)
    competencies: Mapped[List[Dict[str, Any]]] = mapped_column(JSONType, nullable=False, default=list)
    questions: Mapped[List[Dict[str, Any]]] = mapped_column(JSONType, nullable=False, default=list)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)

    # Which model drafted it and what that cost on the user's key.
    provider: Mapped[str] = mapped_column(String(32), nullable=False)
    model: Mapped[str] = mapped_column(String(200), nullable=False)
    input_tokens: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    output_tokens: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
