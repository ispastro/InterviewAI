import uuid
from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.models import JobStatus


def _clean_items(items: List[str]) -> List[str]:
    cleaned = [item.strip() for item in items if item and item.strip()]
    if any(len(item) > 500 for item in cleaned):
        raise ValueError("Each item must be at most 500 characters")
    return cleaned


class JobCreate(BaseModel):
    title: str = Field(..., min_length=2, max_length=255)
    description: str = Field(..., min_length=20, max_length=20000)
    requirements: List[str] = Field(default_factory=list, max_length=50,
                                    description="Skills and experience the interview should assess")
    culture_values: List[str] = Field(default_factory=list, max_length=20,
                                      description="Company values the interview should probe for")
    location: Optional[str] = Field(None, max_length=255)
    employment_type: Optional[str] = Field(None, max_length=50)
    status: JobStatus = JobStatus.DRAFT

    @field_validator("requirements", "culture_values")
    @classmethod
    def clean_lists(cls, value: List[str]) -> List[str]:
        return _clean_items(value)


class JobUpdate(BaseModel):
    title: Optional[str] = Field(None, min_length=2, max_length=255)
    description: Optional[str] = Field(None, min_length=20, max_length=20000)
    requirements: Optional[List[str]] = Field(None, max_length=50)
    culture_values: Optional[List[str]] = Field(None, max_length=20)
    location: Optional[str] = Field(None, max_length=255)
    employment_type: Optional[str] = Field(None, max_length=50)
    status: Optional[JobStatus] = None

    @field_validator("requirements", "culture_values")
    @classmethod
    def clean_lists(cls, value: Optional[List[str]]) -> Optional[List[str]]:
        return None if value is None else _clean_items(value)


class JobResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    organization_id: uuid.UUID
    title: str
    description: str
    requirements: List[str]
    culture_values: List[str]
    location: Optional[str]
    employment_type: Optional[str]
    status: JobStatus
    created_by_user_id: Optional[uuid.UUID]
    created_at: datetime
    updated_at: datetime
