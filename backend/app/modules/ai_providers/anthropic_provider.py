"""Adapter for users who bring an Anthropic key, on the official ``anthropic`` SDK.

Notes on the API this relies on:
- Sampling parameters (temperature, top_p, top_k) are not sent: current Claude
  models reject them, and the SDK no longer accepts them on messages.create.
- Thinking is left to the model's default rather than configured, because the
  allowed settings differ between models and the user picks the model.
- A safety decline comes back as a normal response with stop_reason "refusal",
  so it is checked before the reply is used.
- Requests stream and the final message is read from the stream, which keeps
  long replies clear of HTTP timeouts.
- The SDK retries throttling and server errors itself (max_retries).
"""

from contextlib import asynccontextmanager
from typing import Any, AsyncIterator, Optional, Sequence

import anthropic

from app.core.exceptions import ValidationError
from app.modules.ai_providers.base import (
    ChatMessage,
    ChatResult,
    FinishReason,
    ModelOption,
    ProviderAuthError,
    ProviderContextTooLarge,
    ProviderModelError,
    ProviderOutputLimit,
    ProviderPermissionError,
    ProviderQuotaExceeded,
    ProviderRateLimited,
    ProviderRefusal,
    ProviderUnavailable,
    StreamEvent,
    Usage,
    looks_like_context,
    looks_like_output_limit,
    looks_like_quota,
    normalize_messages,
    scrub,
)

# Fixed, so a stray ANTHROPIC_BASE_URL in the server's environment can never
# send a user's key somewhere else.
API_BASE_URL = "https://api.anthropic.com"
OPENING_TURN = "Please begin."

# Out of money rather than throttled. Some of these subclass RateLimitError,
# so they must be matched before it: retrying would never help.
_QUOTA_ERRORS = tuple(
    getattr(anthropic, name)
    for name in (
        "PaymentRequiredError",
        "EnforcedSpendLimitReachedError",
        "ContractSpendLimitReachedError",
        "LinkedOrganizationSpendLimitReachedError",
    )
    if hasattr(anthropic, name)
)
_TOO_LARGE_ERRORS = tuple(
    getattr(anthropic, name) for name in ("RequestTooLargeError", "ContentTooLargeError") if hasattr(anthropic, name)
)


class AnthropicProvider:
    provider = "anthropic"

    def __init__(
        self,
        *,
        api_key: str,
        model: str = "",
        http_client: Optional[anthropic.DefaultAsyncHttpxClient] = None,
        timeout: float = 60.0,
        max_retries: int = 2,
    ):
        self.model = model
        self._api_key = api_key
        self._http_client = http_client
        self._timeout = timeout
        self._max_retries = max_retries

    @asynccontextmanager
    async def _client(self) -> AsyncIterator[anthropic.AsyncAnthropic]:
        client = anthropic.AsyncAnthropic(
            api_key=self._api_key,
            base_url=API_BASE_URL,
            timeout=self._timeout,
            max_retries=self._max_retries,
            http_client=self._http_client,
        )
        try:
            yield client
        except anthropic.APIStatusError as exc:
            raise self._translate(exc) from exc
        except anthropic.APIConnectionError as exc:  # includes APITimeoutError
            raise ProviderUnavailable("Could not reach Anthropic", self._detail(exc)) from exc
        finally:
            await client.close()

    def _translate(self, exc: anthropic.APIStatusError) -> Exception:
        detail = self._detail(exc)
        message = getattr(exc, "message", "") or ""
        if isinstance(exc, _QUOTA_ERRORS) or looks_like_quota(message):
            return ProviderQuotaExceeded("Your Anthropic account is out of credit or over its spend limit", detail)
        if isinstance(exc, anthropic.AuthenticationError):
            return ProviderAuthError("Anthropic rejected this API key", detail)
        if isinstance(exc, anthropic.PermissionDeniedError):
            return ProviderPermissionError("This Anthropic key is not allowed to do that", detail)
        if isinstance(exc, anthropic.BadRequestError) and looks_like_output_limit(message):
            return ProviderOutputLimit("This Claude model cannot write a reply that long", detail)
        if isinstance(exc, _TOO_LARGE_ERRORS) or looks_like_context(message):
            return ProviderContextTooLarge("The request is too long for this Claude model", detail)
        if isinstance(exc, anthropic.NotFoundError):
            return ProviderModelError(f"Anthropic does not offer the model '{self.model}' to this key", detail)
        if isinstance(exc, anthropic.RateLimitError):
            return ProviderRateLimited("Anthropic is rate limiting this key; try again shortly", detail)
        if exc.status_code >= 500:
            return ProviderUnavailable(f"Anthropic had a server error ({exc.status_code})", detail)
        return ValidationError(f"Anthropic refused the request ({exc.status_code})", detail)

    def _detail(self, exc: Exception) -> str:
        return scrub(getattr(exc, "message", None) or str(exc), self._api_key)

    async def list_models(self) -> list[ModelOption]:
        async with self._client() as client:
            return [
                ModelOption(id=m.id, name=m.display_name, context_window=getattr(m, "max_input_tokens", None))
                async for m in client.models.list(limit=100)
            ]

    def _request(self, messages: Sequence[ChatMessage], max_tokens: int) -> dict[str, Any]:
        normalized = normalize_messages(messages)
        system = next((m.content for m in normalized if m.role == "system"), "")
        turns = [{"role": m.role, "content": m.content} for m in normalized if m.role != "system"]
        # The Messages API wants the conversation to open with the user. An
        # interviewer usually speaks first, so give it a neutral opening turn.
        if not turns or turns[0]["role"] != "user":
            turns.insert(0, {"role": "user", "content": OPENING_TURN})
        request: dict[str, Any] = {"model": self.model, "max_tokens": max_tokens, "messages": turns}
        if system:
            request["system"] = system
        return request

    def _finish(self, message: Any) -> FinishReason:
        if message.stop_reason == "refusal":
            category = getattr(message.stop_details, "category", None) if message.stop_details else None
            raise ProviderRefusal("Claude declined to answer", f"category: {category}" if category else None)
        if message.stop_reason in ("end_turn", "stop_sequence"):
            return "stop"
        if message.stop_reason == "max_tokens":
            return "length"
        return "other"

    @staticmethod
    def _usage(message: Any) -> Optional[Usage]:
        usage = getattr(message, "usage", None)
        if usage is None:
            return None
        return Usage(input_tokens=usage.input_tokens, output_tokens=usage.output_tokens)

    async def complete(
        self, messages: Sequence[ChatMessage], *, max_tokens: int, json_output: bool = False
    ) -> ChatResult:
        async with self._client() as client:
            async with client.messages.stream(**self._request(messages, max_tokens)) as stream:
                message = await stream.get_final_message()
        finish = self._finish(message)
        text = "".join(block.text for block in message.content if block.type == "text")
        return ChatResult(text=text, finish_reason=finish, usage=self._usage(message))

    async def stream(self, messages: Sequence[ChatMessage], *, max_tokens: int) -> AsyncIterator[StreamEvent]:
        async with self._client() as client:
            async with client.messages.stream(**self._request(messages, max_tokens)) as stream:
                async for text in stream.text_stream:
                    yield StreamEvent(text=text)
                message = await stream.get_final_message()
        yield StreamEvent(finish_reason=self._finish(message), usage=self._usage(message))
