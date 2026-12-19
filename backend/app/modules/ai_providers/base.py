"""The contract every AI provider adapter meets, and what it reports back.

The interview engine talks to ``ChatProvider`` only, so it does not care whose
key or which vendor sits behind it. Adapters translate vendor failures into
the exceptions below. Each one tells the engine what to do next:

    ProviderAuthError         key rejected or revoked: ask for a new key
    ProviderPermissionError   key works but may not do this: the key's scopes
    ProviderQuotaExceeded     out of credit: the user tops up; never retried
    ProviderRateLimited       throttled: retried briefly, then pause and resume
    ProviderModelError        model gone or not allowed: pick another model
    ProviderContextTooLarge   input too long for the model or plan: shorten it
    ProviderOutputLimit       asked for a longer reply than the model allows: ask for less
    ProviderUnavailable       provider down or unreachable: retry or fail over
    ProviderRefusal           the model declined: rephrase, never retry blindly

Messages are safe to show the user: keys are scrubbed out (see ``scrub``).
"""

import re
from dataclasses import dataclass
from typing import AsyncIterator, Literal, Optional, Protocol, Sequence

from app.core.exceptions import AIServiceError, QuotaExceededError, RateLimitError, ValidationError

Role = Literal["system", "user", "assistant"]
FinishReason = Literal["stop", "length", "other"]


@dataclass(frozen=True)
class ChatMessage:
    role: Role
    content: str


@dataclass(frozen=True)
class ModelOption:
    id: str
    name: Optional[str] = None
    # Only when the provider reports it; None means unknown.
    context_window: Optional[int] = None


@dataclass(frozen=True)
class Usage:
    input_tokens: Optional[int] = None
    output_tokens: Optional[int] = None


@dataclass(frozen=True)
class ChatResult:
    text: str
    finish_reason: FinishReason
    usage: Optional[Usage] = None

    @property
    def truncated(self) -> bool:
        return self.finish_reason == "length"


@dataclass(frozen=True)
class StreamEvent:
    """A piece of reply text, or (last) how the reply ended and what it cost."""

    text: str = ""
    finish_reason: Optional[FinishReason] = None
    usage: Optional[Usage] = None


class ProviderAuthError(ValidationError):
    pass


class ProviderPermissionError(ProviderAuthError):
    pass


class ProviderQuotaExceeded(QuotaExceededError):
    pass


class ProviderRateLimited(RateLimitError):
    pass


class ProviderModelError(ValidationError):
    pass


class ProviderContextTooLarge(ValidationError):
    pass


class ProviderOutputLimit(ValidationError):
    pass


class ProviderListingUnavailable(ValidationError):
    """The endpoint has no model list; the key may still be able to chat."""


class ProviderUnavailable(AIServiceError):
    pass


class ProviderRefusal(AIServiceError):
    pass


class ChatProvider(Protocol):
    provider: str
    model: str

    async def list_models(self) -> list[ModelOption]:
        """Chat models this key can use. Costs no tokens."""

    async def complete(
        self, messages: Sequence[ChatMessage], *, max_tokens: int, json_output: bool = False
    ) -> ChatResult:
        """The model's full reply. json_output asks for a JSON object where the provider
        supports it; callers still parse and validate the text."""

    def stream(self, messages: Sequence[ChatMessage], *, max_tokens: int) -> AsyncIterator[StreamEvent]:
        """The reply as it is generated; the last event carries finish_reason and usage."""


def normalize_messages(messages: Sequence[ChatMessage]) -> list[ChatMessage]:
    """One system message first, no empty turns, no two turns in a row from the same role.

    Several providers and most self-hosted chat templates reject anything else.
    """
    system = "\n\n".join(m.content.strip() for m in messages if m.role == "system" and m.content.strip())
    turns: list[ChatMessage] = []
    for message in messages:
        content = message.content.strip()
        if message.role == "system" or not content:
            continue
        if turns and turns[-1].role == message.role:
            turns[-1] = ChatMessage(message.role, f"{turns[-1].content}\n\n{content}")
        else:
            turns.append(ChatMessage(message.role, content))
    return ([ChatMessage("system", system)] if system else []) + turns


# Models that cannot hold a text conversation: embeddings, speech, images,
# moderation and legacy completion models.
_NON_CHAT = re.compile(
    r"embed|whisper|tts|speech|transcribe|audio|realtime|dall-e|image|imagen|veo|orpheus|playai|"
    r"moderation|guard|rerank|babbage|davinci|aqa",
    re.IGNORECASE,
)


def is_chat_model(model_id: str) -> bool:
    return not _NON_CHAT.search(model_id)


_QUOTA = (
    "insufficient_quota", "exceeded your current quota", "credit balance", "insufficient credit",
    "payment required", "billing", "out of credits", "spend limit",
)
_CONTEXT = (
    "context_length_exceeded", "maximum context length", "context window", "prompt is too long",
    "too many tokens", "reduce the length", "request too large", "input is too long",
)


def looks_like_quota(text: str) -> bool:
    lowered = text.lower()
    return any(marker in lowered for marker in _QUOTA)


_OUTPUT_LIMIT = ("max_tokens", "max_completion_tokens", "output tokens", "max_output_tokens")


def looks_like_output_limit(text: str) -> bool:
    lowered = text.lower()
    return any(marker in lowered for marker in _OUTPUT_LIMIT)


def looks_like_context(text: str) -> bool:
    lowered = text.lower()
    return any(marker in lowered for marker in _CONTEXT)


def scrub(text: str, secret: str, limit: int = 300) -> str:
    """Remove the key from text that came back from a provider, and keep it short."""
    if secret:
        text = text.replace(secret, "[redacted]")
    text = " ".join(text.split())
    return text[:limit]
