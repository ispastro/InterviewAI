"""From a pasted job description to a practice plan, with a scripted model.

No database and no network: the provider is a fake that returns the replies
each test scripts, and records what it was asked.
"""

import copy
import json

import pytest

from app.core.exceptions import AIServiceError, ValidationError
from app.modules.ai_providers.base import (
    ChatResult,
    ProviderAuthError,
    ProviderContextTooLarge,
    ProviderOutputLimit,
    Usage,
)
from app.modules.interview_plans.service import DraftFormatError, JobBrief, build_prompt, generate_plan
from app.modules.practice_plans.extraction import PostingIndex, extract_job_brief, is_grounded
from app.modules.practice_plans.generation import (
    SAFE_MAX_TOKENS,
    ChatPlanGenerator,
    UsageMeter,
    complete_json,
    parse_json_object,
)
from app.modules.practice_plans.service import draft_practice_plan, shorten

POSTING = """Senior Backend Engineer at Acme Payments (remote, full-time)

You will design and run the services that move money for our customers.

What we are looking for:
- 5+ years building backend services in Python
- Deep experience with PostgreSQL and query tuning
- Designing reliable REST APIs
- Running services on Kubernetes in production

How we work: we value ownership and clear written communication.
Benefits: generous equity, 30 days of paid leave, a home office budget."""

BRIEF = {
    "is_job_description": True,
    "title": "Senior Backend Engineer",
    "company": "Acme Payments",
    "seniority": "senior",
    "employment_type": "full-time",
    "location": "remote",
    "requirements": [
        "5+ years building backend services in Python",
        "PostgreSQL and query tuning",
        "Designing reliable REST APIs",
        "Running services on Kubernetes in production",
    ],
    "culture_values": ["ownership", "clear written communication"],
}


def rubric():
    return [
        {"score": s, "label": label, "indicator": f"Candidate shows {label.lower()} evidence of this skill"}
        for s, label in [(1, "Limited"), (2, "Developing"), (3, "Strong"), (4, "Exceptional")]
    ]


def plan_reply(source_texts=("PostgreSQL and query tuning", "ownership")):
    competencies = [
        {"id": f"c{i}", "name": text[:30], "source": "requirement" if i == 1 else "culture_value",
         "source_text": text, "weight": 2, "rubric": rubric()}
        for i, text in enumerate(source_texts, start=1)
    ]
    questions = [
        {"id": "q1", "competency_id": "c1", "kind": "technical",
         "text": "Walk me through how you tuned a slow PostgreSQL query."},
        {"id": "q2", "competency_id": "c1", "text": "Tell me about an index you chose not to add, and why."},
        {"id": "q3", "competency_id": "c2", "text": "Tell me about a time you owned a problem nobody had assigned."},
    ]
    return {"duration_minutes": 30, "competencies": competencies, "questions": questions}


class ScriptedProvider:
    """Answers each ``complete`` call with the next scripted reply.

    A reply is a dict (sent as JSON), a string (sent as is), a ChatResult, or
    an exception to raise.
    """

    provider = "groq"
    model = "llama-test"

    def __init__(self, *replies):
        self.replies = list(replies)
        self.calls = []

    async def complete(self, messages, *, max_tokens, json_output=False):
        self.calls.append({"messages": messages, "max_tokens": max_tokens, "json_output": json_output})
        reply = self.replies.pop(0)
        if isinstance(reply, Exception):
            raise reply
        if isinstance(reply, ChatResult):
            return reply
        text = reply if isinstance(reply, str) else json.dumps(reply)
        return ChatResult(text, "stop", Usage(100, 50))

    def prompt(self, index):
        return self.calls[index]["messages"][-1].content


# --- Reading JSON from any model --------------------------------------------------


@pytest.mark.parametrize("text", [
    '{"a": 1}',
    '```json\n{"a": 1}\n```',
    'Here is the plan:\n{"a": 1}\nGood luck!',
])
def test_json_is_found_inside_fences_and_chatter(text):
    assert parse_json_object(text) == {"a": 1}


@pytest.mark.parametrize("text", ["", "I cannot help with that.", '{"a": ', "[1, 2]"])
def test_replies_without_a_json_object_are_draft_errors(text):
    with pytest.raises(DraftFormatError):
        parse_json_object(text)


async def test_a_cut_off_reply_is_asked_for_again_with_more_room():
    provider = ScriptedProvider(ChatResult('{"a": ', "length", Usage(10, 1000)), {"a": 1})
    meter = UsageMeter()
    assert await complete_json(provider, [], meter, max_tokens=1000, ceiling=4000) == {"a": 1}
    assert [c["max_tokens"] for c in provider.calls] == [1000, 2000]
    assert all(c["json_output"] for c in provider.calls)
    assert (meter.input_tokens, meter.output_tokens, meter.calls) == (110, 1050, 2)


async def test_a_reply_still_cut_off_at_the_ceiling_is_a_draft_error():
    cut = ChatResult('{"a": ', "length")
    provider = ScriptedProvider(cut, cut)
    with pytest.raises(DraftFormatError, match="cut off"):
        await complete_json(provider, [], UsageMeter(), max_tokens=3000, ceiling=4000)
    assert [c["max_tokens"] for c in provider.calls] == [3000, 4000]


async def test_a_model_with_a_lower_output_limit_is_asked_again_within_it():
    provider = ScriptedProvider(ProviderOutputLimit("too long"), ChatResult('{"a": ', "length"), {"a": 1})
    with pytest.raises(DraftFormatError):
        await complete_json(provider, [], UsageMeter(), max_tokens=8000, ceiling=16000)
    # Fell back to the safe budget and never went above it again.
    assert [c["max_tokens"] for c in provider.calls] == [8000, SAFE_MAX_TOKENS]


async def test_an_output_limit_below_the_safe_budget_is_reported():
    provider = ScriptedProvider(ProviderOutputLimit("too long"))
    with pytest.raises(ProviderOutputLimit):
        await complete_json(provider, [], UsageMeter(), max_tokens=SAFE_MAX_TOKENS, ceiling=8000)


# --- Grounding in the posting ------------------------------------------------------


@pytest.mark.parametrize("item", [
    "5+ years building backend services in Python",  # verbatim
    "PostgreSQL and query tuning",                    # a shortened phrase
    "building Python backend services",               # reordered
    "Ownership",                                      # case
])
def test_items_from_the_posting_are_grounded(item):
    assert is_grounded(item, PostingIndex(POSTING))


@pytest.mark.parametrize("item", [
    "Rust",
    "Experience with Kafka and event streaming",
    "Machine learning with PyTorch",
    "years of experience",  # nothing meaningful left to match
])
def test_items_the_posting_never_mentions_are_not(item):
    assert not is_grounded(item, PostingIndex(POSTING))


# --- Extracting a brief --------------------------------------------------------------


async def test_a_posting_becomes_a_brief_of_what_it_actually_asks_for():
    invented = copy.deepcopy(BRIEF)
    invented["requirements"].append("Experience with Kafka and event streaming")
    provider = ScriptedProvider(invented)

    extracted = await extract_job_brief(provider, POSTING, UsageMeter())

    assert extracted.brief.title == "Senior Backend Engineer"
    assert extracted.company == "Acme Payments"
    assert "Experience with Kafka and event streaming" not in extracted.brief.requirements
    assert extracted.dropped == ["Experience with Kafka and event streaming"]
    assert extracted.brief.culture_values == ["ownership", "clear written communication"]
    assert "<job_description>" in provider.prompt(0)


async def test_text_that_is_not_a_job_posting_is_refused():
    provider = ScriptedProvider({"is_job_description": False, "reason": "This is a recipe for bread."})
    with pytest.raises(ValidationError, match="does not look like a job description") as caught:
        await extract_job_brief(provider, "Mix flour and water. " * 20, UsageMeter())
    assert caught.value.detail == "This is a recipe for bread."


async def test_too_few_grounded_requirements_are_retried_with_feedback():
    invented = dict(BRIEF, requirements=["Rust", "Haskell", "Python"])
    provider = ScriptedProvider(invented, BRIEF)

    extracted = await extract_job_brief(provider, POSTING, UsageMeter())

    assert len(extracted.brief.requirements) == 4
    assert "only 1 of the requirements" in provider.prompt(1)


async def test_a_posting_that_never_yields_requirements_is_explained():
    invented = dict(BRIEF, requirements=["Rust", "Haskell"])
    with pytest.raises(ValidationError, match="enough requirements"):
        await extract_job_brief(ScriptedProvider(invented, invented), POSTING, UsageMeter())


async def test_unreadable_answers_are_retried_then_reported_as_an_ai_failure():
    provider = ScriptedProvider("no json here", "still none")
    with pytest.raises(AIServiceError, match="Could not read"):
        await extract_job_brief(provider, POSTING, UsageMeter())
    assert "did not return JSON" in provider.prompt(1)


# --- Designing the plan --------------------------------------------------------------


def brief(**changes):
    return JobBrief(**{
        "title": "Senior Backend Engineer", "description": POSTING,
        "requirements": BRIEF["requirements"], "culture_values": BRIEF["culture_values"], **changes,
    })


def test_the_cv_is_fenced_and_only_tailors_questions():
    prompt = build_prompt(brief(), None, candidate_background="Built a ledger at Foo Bank.", duration_minutes=45)
    assert "<candidate_background>\nBuilt a ledger at Foo Bank.\n</candidate_background>" in prompt
    assert "never changes which" in prompt
    assert "Design a 45-minute interview" in prompt
    assert '"duration_minutes": 45' in prompt


async def test_an_unreadable_draft_is_retried_with_feedback():
    provider = ScriptedProvider("Sure! Here's a plan.", plan_reply())
    plan = await generate_plan(ChatPlanGenerator(provider), brief(), None)
    assert [c.source_text for c in plan.competencies] == ["PostgreSQL and query tuning", "ownership"]
    assert "did not return JSON" in provider.prompt(1)


async def test_provider_errors_are_not_retried():
    provider = ScriptedProvider(ProviderAuthError("rejected this API key"), plan_reply())
    with pytest.raises(ProviderAuthError):
        await generate_plan(ChatPlanGenerator(provider), brief(), None)
    assert len(provider.calls) == 1


async def test_a_plan_on_a_skill_the_posting_never_asked_for_is_rejected():
    provider = ScriptedProvider(plan_reply(("Rust", "ownership")), plan_reply(("Rust", "ownership")))
    with pytest.raises(AIServiceError, match="Could not draft"):
        await generate_plan(ChatPlanGenerator(provider), brief(), None)


async def test_the_whole_flow_records_the_model_and_what_it_cost():
    invented = copy.deepcopy(BRIEF)
    invented["requirements"].append("Rust")
    provider = ScriptedProvider(invented, plan_reply())

    draft = await draft_practice_plan(provider, POSTING, "Built a ledger at Foo Bank.", duration_minutes=45)

    assert (draft.provider, draft.model) == ("groq", "llama-test")
    assert draft.plan.duration_minutes == 45
    assert (draft.meter.input_tokens, draft.meter.output_tokens) == (200, 100)
    assert "not in the posting: Rust" in draft.plan.notes
    assert "Built a ledger at Foo Bank." in provider.prompt(1)


async def test_documents_too_big_for_the_model_are_shortened_once_and_noted():
    long_cv = "Shipped payment systems. " * 1000
    provider = ScriptedProvider(BRIEF, ProviderContextTooLarge("too long"), plan_reply())

    draft = await draft_practice_plan(provider, POSTING, long_cv)

    assert "CV was shortened" in draft.plan.notes
    assert len(provider.prompt(2)) < len(provider.prompt(1))


async def test_documents_that_cannot_be_shortened_report_the_context_error():
    provider = ScriptedProvider(BRIEF, ProviderContextTooLarge("too long"))
    with pytest.raises(ProviderContextTooLarge):
        await draft_practice_plan(provider, POSTING, "A short CV that cannot get any shorter.")


def test_shortening_cuts_at_a_word_and_marks_the_cut():
    assert shorten("short", 100) == "short"
    assert shorten(None, 10) is None
    cut = shorten("alpha beta gamma delta epsilon", 20)
    assert cut == "alpha beta gamma\n[...]"
