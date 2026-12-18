"""The contract every AI provider adapter meets, and the errors it raises.

The interview engine talks to ``ChatProvider`` only, so it does not care whose
key or which vendor sits behind it. Adapters translate vendor errors into the
exceptions below, whose messages are safe to show the user: they never contain
the API key (see ``scrub``).
"""

from dataclasses import dataclass
from typing import AsyncIterator, Literal, Optional, Protocol, Sequence

from app.core.exceptions import AIServiceError, RateLimitError, ValidationError

Role = Literal["system", "user", "assistant"]


@dataclass(frozen=True)
class ChatMessage:
    role: Role
    content: str


@dataclass(frozen=True)
class ModelOption:
    id: str
    name: Optional[str] = None


class ProviderAuthError(ValidationError):
    """The provider rejected the key, or the key cannot use this API."""


class ProviderModelError(ValidationError):
    """The chosen model does not exist or the key cannot use it."""


class ProviderRateLimited(RateLimitError):
    """The provider is throttling this key."""


class ProviderUnavailable(AIServiceError):
    """The provider could not be reached or failed on its side."""


class ProviderRefusal(AIServiceError):
    """The model declined to answer."""


class ChatProvider(Protocol):
    provider: str
    model: str

    async def list_models(self) -> list[ModelOption]:
        """Models this key can use. Costs no tokens, so it doubles as a key check."""

    async def complete(self, messages: Sequence[ChatMessage], *, max_tokens: int) -> str:
        """The model's full reply."""

    def stream(self, messages: Sequence[ChatMessage], *, max_tokens: int) -> AsyncIterator[str]:
        """The model's reply, piece by piece as it is generated."""


def scrub(text: str, secret: str, limit: int = 300) -> str:
    """Remove the key from text that came back from a provider, and keep it short."""
    if secret:
        text = text.replace(secret, "[redacted]")
    text = " ".join(text.split())
    return text[:limit]
