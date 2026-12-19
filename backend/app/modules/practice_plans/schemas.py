import uuid
from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.modules.interview_plans.schemas import PlanContent

MAX_JOB_DESCRIPTION = 30000
MAX_CV = 30000


class PracticePlanCreate(BaseModel):
    job_description: str = Field(..., min_length=200, max_length=MAX_JOB_DESCRIPTION)
    cv_text: Optional[str] = Field(None, max_length=MAX_CV)
    duration_minutes: int = Field(30, ge=10, le=60)
    credential_id: Optional[uuid.UUID] = Field(None, description="Which saved key to use; the default if omitted")

    @field_validator("job_description")
    @classmethod
    def strip_description(cls, value: str) -> str:
        value = value.strip()
        if len(value) < 200:
            raise ValueError("Paste the whole job posting (at least 200 characters)")
        return value

    @field_validator("cv_text")
    @classmethod
    def strip_cv(cls, value: Optional[str]) -> Optional[str]:
        value = (value or "").strip()
        return value or None


class PracticePlanRegenerate(BaseModel):
    duration_minutes: Optional[int] = Field(None, ge=10, le=60)
    credential_id: Optional[uuid.UUID] = None


class PracticePlanSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    role_title: str
    company: Optional[str]
    seniority: Optional[str]
    duration_minutes: int
    version: int
    created_at: datetime
    updated_at: datetime


class PracticePlanResponse(PlanContent):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    role_title: str
    company: Optional[str]
    seniority: Optional[str]
    requirements: List[str]
    culture_values: List[str]
    job_description: str
    cv_text: Optional[str]
    version: int
    provider: str
    model: str
    input_tokens: int
    output_tokens: int
    created_at: datetime
    updated_at: datetime


class ExtractedText(BaseModel):
    text: str
    filename: str
    characters: int
