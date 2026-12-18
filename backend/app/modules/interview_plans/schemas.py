"""Shapes and rules for company profiles and interview plans.

The same ``PlanContent`` model validates AI drafts and recruiter edits, so a
plan can only be stored if it is structurally sound and fair:

* every question assesses a competency in the plan, and every competency is
  assessed by at least one question;
* every rubric has four behaviour-anchored levels, scored 1 to 4;
* no question or follow-up asks about protected characteristics
  (age, family, religion, origin, health and similar).

Whether each competency traces back to the job's own requirements or values is
checked against the job in ``service.py``.
"""

import re
import uuid
from datetime import datetime
from enum import Enum
from typing import List, Literal, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from app.models import PlanStatus

# ---------------------------------------------------------------------------
# Company profile
# ---------------------------------------------------------------------------


class InterviewTone(str, Enum):
    WARM = "warm"
    NEUTRAL = "neutral"
    FORMAL = "formal"


class CompanyValue(BaseModel):
    name: str = Field(..., min_length=2, max_length=80)
    description: str = Field("", max_length=500)

    @field_validator("name", "description")
    @classmethod
    def strip(cls, value: str) -> str:
        return value.strip()


class CompanyProfileUpdate(BaseModel):
    about: str = Field("", max_length=5000, description="What the company does and how it works")
    values: List[CompanyValue] = Field(default_factory=list, max_length=12)
    interview_guidelines: List[str] = Field(
        default_factory=list,
        max_length=15,
        description="Rules every interview should follow, e.g. 'No brain-teasers'",
    )
    interview_tone: InterviewTone = InterviewTone.WARM

    @field_validator("interview_guidelines")
    @classmethod
    def clean_guidelines(cls, items: List[str]) -> List[str]:
        cleaned = [item.strip() for item in items if item and item.strip()]
        if any(len(item) > 300 for item in cleaned):
            raise ValueError("Each guideline must be at most 300 characters")
        return cleaned

    @model_validator(mode="after")
    def unique_value_names(self) -> "CompanyProfileUpdate":
        names = [v.name.lower() for v in self.values]
        if len(names) != len(set(names)):
            raise ValueError("Company values must have distinct names")
        return self


class CompanyProfileResponse(CompanyProfileUpdate):
    model_config = ConfigDict(from_attributes=True)

    organization_id: uuid.UUID
    updated_at: Optional[datetime] = None


# ---------------------------------------------------------------------------
# Interview plan
# ---------------------------------------------------------------------------

# Questions an interviewer must not ask. Phrases rather than single words, so
# legitimate technical terms ("race condition", "child process") still pass.
PROHIBITED_PATTERNS = [
    (r"\bhow old\b|\byour age\b|\bwhat year were you born\b|\bdate of birth\b", "age"),
    (r"\b(are|were) you (married|single|divorced|engaged|pregnant)\b|\bmarital status\b|\bpregnan", "family status"),
    (r"\b(do you have|have any|plan(ning)? to have|plans? for) (any )?(children|kids|a family)\b|\bmaiden name\b", "family status"),
    (r"\byour (religion|faith|church|mosque|synagogue|temple)\b|\breligious (beliefs|practice|holidays)\b", "religion"),
    (r"\byour (nationality|ethnicity|race|national origin|native country|accent)\b|\bwhere are you (originally |really )?from\b", "national or ethnic origin"),
    (r"\bdisabilit|\b(medical|health|mental health) (condition|history|issues?)\b|\bsick days\b", "health or disability"),
    (r"\byour (gender|sex)\b|\bsexual orientation\b", "sex or sexual orientation"),
    (r"\bpolitical (party|views|affiliation)\b|\bunion member", "political or union affiliation"),
]
_PROHIBITED = [(re.compile(pattern, re.IGNORECASE), topic) for pattern, topic in PROHIBITED_PATTERNS]


def prohibited_topic(text: str) -> Optional[str]:
    """Return the protected topic a piece of interview text touches, if any."""
    for pattern, topic in _PROHIBITED:
        if pattern.search(text):
            return topic
    return None


class RubricLevel(BaseModel):
    score: int = Field(..., ge=1, le=4)
    label: str = Field(..., min_length=2, max_length=40)
    indicator: str = Field(..., min_length=10, max_length=400, description="Observable behaviour at this level")


class Competency(BaseModel):
    id: str = Field(..., pattern=r"^[a-z0-9_-]{1,32}$")
    name: str = Field(..., min_length=2, max_length=80)
    source: Literal["requirement", "culture_value"]
    source_text: str = Field(..., min_length=2, max_length=500, description="The requirement or value this assesses")
    description: str = Field("", max_length=500)
    weight: int = Field(2, ge=1, le=3, description="1 = nice to have, 3 = critical")
    rubric: List[RubricLevel]

    @field_validator("rubric")
    @classmethod
    def four_ordered_levels(cls, levels: List[RubricLevel]) -> List[RubricLevel]:
        if sorted(level.score for level in levels) != [1, 2, 3, 4]:
            raise ValueError("A rubric needs exactly one level for each score from 1 to 4")
        return sorted(levels, key=lambda level: level.score)


class Question(BaseModel):
    id: str = Field(..., pattern=r"^[a-z0-9_-]{1,32}$")
    competency_id: str
    kind: Literal["behavioral", "technical", "situational", "motivation"] = "behavioral"
    text: str = Field(..., min_length=10, max_length=600)
    purpose: str = Field("", max_length=400, description="What a good answer reveals")
    follow_ups: List[str] = Field(default_factory=list, max_length=4)

    @field_validator("follow_ups")
    @classmethod
    def clean_follow_ups(cls, items: List[str]) -> List[str]:
        cleaned = [item.strip() for item in items if item and item.strip()]
        if any(len(item) > 400 for item in cleaned):
            raise ValueError("Each follow-up must be at most 400 characters")
        return cleaned


class PlanContent(BaseModel):
    duration_minutes: int = Field(30, ge=10, le=90)
    competencies: List[Competency] = Field(..., min_length=2, max_length=8)
    questions: List[Question] = Field(..., min_length=3, max_length=15)
    notes: Optional[str] = Field(None, max_length=2000)

    @model_validator(mode="after")
    def consistent_and_fair(self) -> "PlanContent":
        competency_ids = [c.id for c in self.competencies]
        if len(competency_ids) != len(set(competency_ids)):
            raise ValueError("Competency ids must be unique")
        question_ids = [q.id for q in self.questions]
        if len(question_ids) != len(set(question_ids)):
            raise ValueError("Question ids must be unique")

        known = set(competency_ids)
        for question in self.questions:
            if question.competency_id not in known:
                raise ValueError(f"Question {question.id} assesses unknown competency '{question.competency_id}'")
        uncovered = known - {q.competency_id for q in self.questions}
        if uncovered:
            raise ValueError(f"No question assesses: {', '.join(sorted(uncovered))}")

        for question in self.questions:
            for text in [question.text, *question.follow_ups]:
                topic = prohibited_topic(text)
                if topic:
                    raise ValueError(f"Question {question.id} touches a protected topic ({topic}): \"{text}\"")
        return self


class InterviewPlanResponse(PlanContent):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    organization_id: uuid.UUID
    job_id: uuid.UUID
    status: PlanStatus
    version: int
    generated_by_model: Optional[str]
    approved_by_user_id: Optional[uuid.UUID]
    approved_at: Optional[datetime]
    created_at: datetime
    updated_at: datetime
