"""From a pasted job description (and optionally a CV) to a practice interview plan.

Two steps, both on the developer's own key and their analysis model:

1. ``extract_job_brief`` reads the posting into a title and a list of
   requirements and values, keeping only what is found in the posting's text.
2. ``generate_plan`` (the same engine companies use) designs the interview
   from that brief, checked for structure, fairness and grounding.

If the documents do not fit the model's context window they are shortened
once and the step retried; the plan's notes say what was shortened.
"""

import logging
from dataclasses import dataclass, replace
from typing import List, Optional

from app.core.rate_limit import SlidingWindowLimiter
from app.modules.ai_providers.base import ChatProvider, ProviderContextTooLarge
from app.modules.interview_plans.schemas import PlanContent
from app.modules.interview_plans.service import generate_plan
from app.modules.practice_plans.extraction import ExtractedBrief, extract_job_brief
from app.modules.practice_plans.generation import ChatPlanGenerator, UsageMeter

logger = logging.getLogger(__name__)

# Used only when the full documents do not fit the model's context window.
SHORT_JOB_DESCRIPTION = 8000
SHORT_CV = 6000
MAX_NOTES = 2000

# Each plan costs the user a few model calls on their own key; this stops a
# runaway client from spending it.
plan_limiter = SlidingWindowLimiter(10, 3600)


def limit_plan_generation(user_id) -> None:
    plan_limiter.hit(user_id, message="Too many plans generated in the last hour. Try again later.")


def shorten(text: Optional[str], limit: int) -> Optional[str]:
    """The start of ``text`` up to ``limit`` characters, cut at a word boundary."""
    if text is None or len(text) <= limit:
        return text
    cut = text[:limit]
    space = cut.rfind(" ")
    if space > limit // 2:
        cut = cut[:space]
    return cut.rstrip() + "\n[...]"


@dataclass
class PracticeDraft:
    extracted: ExtractedBrief
    plan: PlanContent
    provider: str
    model: str
    meter: UsageMeter


async def _extract(provider: ChatProvider, job_description: str, meter: UsageMeter, notes: List[str]):
    try:
        return await extract_job_brief(provider, job_description, meter)
    except ProviderContextTooLarge:
        shorter = shorten(job_description, SHORT_JOB_DESCRIPTION)
        if shorter == job_description:
            raise
        notes.append("The job description was shortened to fit this model's context window.")
        return await extract_job_brief(provider, shorter, meter)


async def _plan(generator, extracted: ExtractedBrief, cv_text, duration_minutes, notes: List[str]):
    brief = extracted.brief
    try:
        return await generate_plan(
            generator, brief, None, candidate_background=cv_text, duration_minutes=duration_minutes
        )
    except ProviderContextTooLarge:
        shorter_cv = shorten(cv_text, SHORT_CV)
        shorter_jd = shorten(brief.description, SHORT_JOB_DESCRIPTION)
        if shorter_cv == cv_text and shorter_jd == brief.description:
            raise
        if shorter_cv != cv_text:
            notes.append("Your CV was shortened to fit this model's context window.")
        if shorter_jd != brief.description:
            notes.append("The job description was shortened to fit this model's context window.")
        return await generate_plan(
            generator,
            replace(brief, description=shorter_jd),
            None,
            candidate_background=shorter_cv,
            duration_minutes=duration_minutes,
        )


def _notes(plan: PlanContent, extracted: ExtractedBrief, notes: List[str]) -> Optional[str]:
    parts = list(dict.fromkeys(notes))  # keep order, drop repeats
    if extracted.dropped:
        parts.append(
            "Left out because they are not in the posting: " + "; ".join(extracted.dropped) + "."
        )
    if plan.notes:
        parts.append(plan.notes)
    text = "\n".join(parts).strip()
    if len(text) > MAX_NOTES:
        text = text[: MAX_NOTES - 3].rstrip() + "..."
    return text or None


async def draft_practice_plan(
    provider: ChatProvider,
    job_description: str,
    cv_text: Optional[str],
    duration_minutes: int = 30,
) -> PracticeDraft:
    meter = UsageMeter()
    notes: List[str] = []
    extracted = await _extract(provider, job_description, meter, notes)
    generator = ChatPlanGenerator(provider, meter)
    plan = await _plan(generator, extracted, cv_text, duration_minutes, notes)
    plan = plan.model_copy(update={"notes": _notes(plan, extracted, notes)})
    return PracticeDraft(extracted, plan, provider.provider, provider.model, meter)
