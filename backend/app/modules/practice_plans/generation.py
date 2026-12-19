"""Getting JSON out of whichever model the user brought.

Models differ in how reliably they return JSON and how long a reply they will
write, so every JSON request goes through ``complete_json``:

* JSON mode is requested where the provider supports it; the reply is still
  parsed tolerantly (code fences and chatter around the object are ignored).
* A reply cut off by the token budget is asked for again with twice the room,
  up to a ceiling.
* A model that refuses the budget itself (its output limit is lower) is asked
  again with a budget every current chat model accepts.

Anything still unusable raises ``DraftFormatError``, which the plan drafter
retries with feedback. Provider errors (bad key, no credit, model gone,
context too large) are not caught here: the caller decides what they mean.
"""

import json
from dataclasses import dataclass
from typing import Any, Dict, List, Optional

from app.modules.ai_providers.base import ChatMessage, ChatProvider, ProviderOutputLimit, Usage
from app.modules.interview_plans.service import DraftFormatError

# Every current chat model accepts a reply budget of this size.
SAFE_MAX_TOKENS = 4096


@dataclass
class UsageMeter:
    """Tokens spent across every call made for one plan, for the user's records."""

    input_tokens: int = 0
    output_tokens: int = 0
    calls: int = 0

    def add(self, usage: Optional[Usage]) -> None:
        self.calls += 1
        if usage is not None:
            self.input_tokens += usage.input_tokens or 0
            self.output_tokens += usage.output_tokens or 0


def parse_json_object(text: str) -> Dict[str, Any]:
    """The JSON object in a model's reply, tolerating fences and prose around it."""
    cleaned = (text or "").strip()
    if not cleaned:
        raise DraftFormatError("The AI returned an empty answer", "Return the JSON object")
    try:
        value = json.loads(cleaned)
    except json.JSONDecodeError:
        start, end = cleaned.find("{"), cleaned.rfind("}")
        if start == -1 or end <= start:
            raise DraftFormatError("The AI did not return JSON", "Return only the JSON object, with no prose")
        try:
            value = json.loads(cleaned[start : end + 1])
        except json.JSONDecodeError as error:
            raise DraftFormatError(
                "The AI returned malformed JSON", f"{error.msg} at character {error.pos}"
            ) from None
    if not isinstance(value, dict):
        raise DraftFormatError("The AI did not return a JSON object", "Return one JSON object, not a list")
    return value


async def complete_json(
    provider: ChatProvider,
    messages: List[ChatMessage],
    meter: UsageMeter,
    *,
    max_tokens: int,
    ceiling: int,
) -> Dict[str, Any]:
    budget, cap = max_tokens, ceiling
    while True:
        try:
            result = await provider.complete(messages, max_tokens=budget, json_output=True)
        except ProviderOutputLimit:
            if budget <= SAFE_MAX_TOKENS:
                raise
            budget = cap = SAFE_MAX_TOKENS
            continue
        meter.add(result.usage)
        if result.truncated:
            if budget >= cap:
                raise DraftFormatError(
                    "The AI's answer was cut off before it finished",
                    "Keep every text field short so the whole JSON object fits",
                )
            budget = min(budget * 2, cap)
            continue
        return parse_json_object(result.text)


class ChatPlanGenerator:
    """Drafts interview plans with the model behind a user's own key."""

    def __init__(
        self,
        provider: ChatProvider,
        meter: Optional[UsageMeter] = None,
        *,
        max_tokens: int = 8000,
        ceiling: int = 16000,
    ) -> None:
        self.provider = provider
        self.meter = meter or UsageMeter()
        self.model_name = f"{provider.provider}:{provider.model}"
        self._max_tokens = max_tokens
        self._ceiling = ceiling

    async def draft(self, prompt: str, system_prompt: str) -> Dict[str, Any]:
        messages = [ChatMessage("system", system_prompt), ChatMessage("user", prompt)]
        return await complete_json(
            self.provider, messages, self.meter, max_tokens=self._max_tokens, ceiling=self._ceiling
        )
