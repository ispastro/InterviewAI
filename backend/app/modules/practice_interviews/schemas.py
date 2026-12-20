import uuid
from datetime import datetime
from typing import Any, Dict, List, Literal, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator

MAX_ANSWER = 8000


class PracticeInterviewStart(BaseModel):
    plan_id: uuid.UUID
    credential_id: Optional[uuid.UUID] = Field(None, description="Which saved key to use; the default if omitted")


class AnswerSubmit(BaseModel):
    text: str = Field(..., min_length=1, max_length=MAX_ANSWER)
    source: Literal["typed", "voice"] = "typed"

    @field_validator("text")
    @classmethod
    def strip_text(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("The answer is empty")
        return value


class TurnResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    seq: int
    kind: str
    question_id: Optional[str]
    ai_text: str
    answer: Optional[str]
    answer_source: Optional[str]
    asked_at: datetime
    answered_at: Optional[datetime]


class PracticeInterviewSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    plan_id: Optional[uuid.UUID]
    role_title: str
    company: Optional[str]
    duration_minutes: int
    status: str
    ended_reason: Optional[str]
    overall_score: Optional[float]
    created_at: datetime
    finished_at: Optional[datetime]


class PracticeInterviewResponse(PracticeInterviewSummary):
    question_index: int
    question_count: int
    elapsed_seconds: float
    turns: List[TurnResponse]
    feedback: Optional[Dict[str, Any]]
    provider: Optional[str]
    model: Optional[str]
    input_tokens: int
    output_tokens: int
