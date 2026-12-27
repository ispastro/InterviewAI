import uuid
from datetime import datetime
from typing import Any, Dict, List, Optional

from sqlalchemy import DateTime, Float, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base
from app.models.job import JSONType


class PracticeInterview(Base):
    """One run of a practice plan: the conversation, where it is, and the feedback.

    The plan's questions and competencies are copied in when the interview
    starts, so regenerating or deleting the plan never changes an interview
    already taken. Every turn is saved as it happens (``PracticeInterviewTurn``),
    so nothing lives only in server memory and an interview can be resumed.

    Private to its owner through row-level security on ``user_id``.
    """

    __tablename__ = "practice_interviews"

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    plan_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True), ForeignKey("practice_plans.id", ondelete="SET NULL"), nullable=True, index=True
    )
    # The key the interview runs on; the user's default if it is deleted.
    credential_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True), ForeignKey("ai_credentials.id", ondelete="SET NULL"), nullable=True
    )

    # A copy of the plan as it was when the interview started.
    role_title: Mapped[str] = mapped_column(String(200), nullable=False)
    company: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    duration_minutes: Mapped[int] = mapped_column(Integer, nullable=False)
    competencies: Mapped[List[Dict[str, Any]]] = mapped_column(JSONType, nullable=False, default=list)
    questions: Mapped[List[Dict[str, Any]]] = mapped_column(JSONType, nullable=False, default=list)

    # in_progress -> finished (no more questions) -> scored (feedback written)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="in_progress")
    # completed | time_up | ended_early
    ended_reason: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)
    finished_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    # Where the conversation is: the main question being discussed, and how
    # many follow-ups or clarifications it has had.
    question_index: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    extra_turns: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

    feedback: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSONType, nullable=True)
    overall_score: Mapped[Optional[float]] = mapped_column(Float, nullable=True)

    # What the interview has cost on the user's key so far.
    provider: Mapped[Optional[str]] = mapped_column(String(32), nullable=True)
    model: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    input_tokens: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    output_tokens: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

    turns: Mapped[List["PracticeInterviewTurn"]] = relationship(
        back_populates="interview",
        order_by="PracticeInterviewTurn.seq",
        cascade="all, delete-orphan",
        lazy="selectin",
    )


class PracticeInterviewTurn(Base):
    """What the interviewer said and, once given, the candidate's answer."""

    __tablename__ = "practice_interview_turns"
    __table_args__ = (UniqueConstraint("interview_id", "seq", name="uq_practice_turn_seq"),)

    interview_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("practice_interviews.id", ondelete="CASCADE"), nullable=False, index=True
    )
    # Repeated from the interview so row-level security needs no join.
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    seq: Mapped[int] = mapped_column(Integer, nullable=False)
    question_id: Mapped[Optional[str]] = mapped_column(String(32), nullable=True)
    # main | follow_up | clarify | closing
    kind: Mapped[str] = mapped_column(String(16), nullable=False)
    ai_text: Mapped[str] = mapped_column(Text, nullable=False)
    answer: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    # typed | voice
    answer_source: Mapped[Optional[str]] = mapped_column(String(10), nullable=True)
    asked_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    answered_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    interview: Mapped[PracticeInterview] = relationship(back_populates="turns")
