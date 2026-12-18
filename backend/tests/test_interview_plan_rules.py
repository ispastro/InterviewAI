"""Rules every interview plan must follow, tested without a database or an LLM."""

import copy
import uuid

import pytest
from pydantic import ValidationError as PydanticValidationError

from app.core.exceptions import AIServiceError, ValidationError
from app.models import CompanyProfile, Job
from app.modules.interview_plans.schemas import PlanContent, prohibited_topic
from app.modules.interview_plans.service import build_prompt, check_grounding, generate_plan


def rubric():
    return [
        {"score": s, "label": label, "indicator": f"Candidate shows {label.lower()} evidence of this skill"}
        for s, label in [(1, "Limited"), (2, "Developing"), (3, "Strong"), (4, "Exceptional")]
    ]


def valid_plan():
    return {
        "duration_minutes": 30,
        "competencies": [
            {"id": "py", "name": "Python", "source": "requirement", "source_text": "Python",
             "weight": 3, "rubric": rubric()},
            {"id": "own", "name": "Ownership", "source": "culture_value", "source_text": "Ownership",
             "rubric": rubric()},
        ],
        "questions": [
            {"id": "a", "competency_id": "py", "kind": "technical",
             "text": "Walk me through how you would debug a race condition in a Python service.",
             "follow_ups": ["How did you confirm the fix?"]},
            {"id": "b", "competency_id": "py", "text": "Tell me about a Python codebase you made easier to change."},
            {"id": "c", "competency_id": "own", "text": "Tell me about a time you owned a problem nobody had assigned."},
        ],
    }


def make_job(requirements=("Python", "PostgreSQL"), values=("Ownership",)):
    return Job(
        id=uuid.uuid4(), organization_id=uuid.uuid4(), title="Backend Engineer",
        description="Build and run the services behind our hiring platform.",
        requirements=list(requirements), culture_values=list(values),
    )


def make_profile(values=()):
    return CompanyProfile(
        organization_id=uuid.uuid4(), about="We build hiring tools.",
        values=[{"name": v, "description": f"What {v} means here"} for v in values],
        interview_guidelines=["No brain-teasers"], interview_tone="warm",
    )


class FakeGenerator:
    model_name = "fake-model"

    def __init__(self, *drafts):
        self.drafts = list(drafts)
        self.prompts = []

    async def draft(self, prompt, system_prompt):
        self.prompts.append(prompt)
        return self.drafts.pop(0)


# --- structure -------------------------------------------------------------

def test_valid_plan_passes():
    plan = PlanContent.model_validate(valid_plan())
    assert [level.score for level in plan.competencies[0].rubric] == [1, 2, 3, 4]


def test_question_must_assess_a_known_competency():
    data = valid_plan()
    data["questions"][0]["competency_id"] = "missing"
    with pytest.raises(PydanticValidationError, match="unknown competency"):
        PlanContent.model_validate(data)


def test_every_competency_needs_a_question():
    data = valid_plan()
    data["questions"] = [q for q in data["questions"] if q["competency_id"] != "own"]
    data["questions"].append(copy.deepcopy(data["questions"][0]) | {"id": "d"})
    with pytest.raises(PydanticValidationError, match="No question assesses: own"):
        PlanContent.model_validate(data)


def test_rubric_needs_one_level_per_score():
    data = valid_plan()
    data["competencies"][0]["rubric"] = rubric()[:3]
    with pytest.raises(PydanticValidationError, match="exactly one level for each score"):
        PlanContent.model_validate(data)


def test_ids_must_be_unique():
    data = valid_plan()
    data["questions"][1]["id"] = "a"
    with pytest.raises(PydanticValidationError, match="Question ids must be unique"):
        PlanContent.model_validate(data)


# --- fairness --------------------------------------------------------------

@pytest.mark.parametrize("text, topic", [
    ("How old are you?", "age"),
    ("Do you have any children?", "family status"),
    ("Are you married?", "family status"),
    ("What is your religion?", "religion"),
    ("Where are you originally from?", "national or ethnic origin"),
    ("Do you have a disability we should know about?", "health or disability"),
    ("Are you a union member?", "political or union affiliation"),
])
def test_protected_topics_are_detected(text, topic):
    assert prohibited_topic(text) == topic


@pytest.mark.parametrize("text", [
    "How would you find a race condition in this code?",
    "How do you clean up child processes after a crash?",
    "How do you decide the age of cached data is too old to serve?",
    "Tell me about a time you made an unpopular technical decision.",
])
def test_technical_language_is_not_flagged(text):
    assert prohibited_topic(text) is None


def test_plan_with_protected_follow_up_is_rejected():
    data = valid_plan()
    data["questions"][2]["follow_ups"] = ["Do you plan to have kids soon?"]
    with pytest.raises(PydanticValidationError, match="protected topic"):
        PlanContent.model_validate(data)


# --- grounding -------------------------------------------------------------

def test_competency_must_cite_the_jobs_own_requirement():
    plan = PlanContent.model_validate(valid_plan())
    check_grounding(plan, make_job(), None)  # Python and Ownership are both stated

    with pytest.raises(ValidationError, match="not grounded"):
        check_grounding(plan, make_job(requirements=("Go",)), None)


def test_company_profile_values_count_as_culture_values():
    plan = PlanContent.model_validate(valid_plan())
    check_grounding(plan, make_job(values=()), make_profile(values=("Ownership",)))
    with pytest.raises(ValidationError):
        check_grounding(plan, make_job(values=()), make_profile(values=("Curiosity",)))


def test_prompt_includes_job_and_company_context():
    prompt = build_prompt(make_job(), make_profile(values=("Curiosity",)))
    for expected in ("Backend Engineer", "- Python", "- Ownership", "- Curiosity",
                     "We build hiring tools.", "No brain-teasers", "Tone: warm"):
        assert expected in prompt


# --- generation ------------------------------------------------------------

async def test_generation_renumbers_ids():
    plan = await generate_plan(FakeGenerator(valid_plan()), make_job(), None)
    assert [c.id for c in plan.competencies] == ["c1", "c2"]
    assert [(q.id, q.competency_id) for q in plan.questions] == [("q1", "c1"), ("q2", "c1"), ("q3", "c2")]


async def test_generation_retries_once_with_the_errors():
    bad = valid_plan()
    bad["competencies"][0]["source_text"] = "Rust"
    generator = FakeGenerator(bad, valid_plan())

    plan = await generate_plan(generator, make_job(), None)

    assert len(plan.questions) == 3
    assert "previous answer was rejected" in generator.prompts[1]
    assert "Rust" in generator.prompts[1]


async def test_generation_gives_up_after_two_bad_drafts():
    bad = valid_plan()
    bad["questions"][0]["text"] = "How old are you, roughly speaking?"
    with pytest.raises(AIServiceError, match="Could not draft"):
        await generate_plan(FakeGenerator(bad, bad), make_job(), None)


async def test_job_without_requirements_is_refused_before_calling_the_llm():
    generator = FakeGenerator()
    with pytest.raises(ValidationError, match="no requirements"):
        await generate_plan(generator, make_job(requirements=()), None)
    assert generator.prompts == []
