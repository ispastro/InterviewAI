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
"""

from contextlib import asynccontextmanager
from typing import Any, AsyncIterator, Optional, Sequence

import anthropic

from app.core.exceptions import ValidationError
from app.modules.ai_providers.base import (
    ChatMessage,
    ModelOption,
    ProviderAuthError,
    ProviderModelError,
    ProviderRateLimited,
    ProviderRefusal,
    ProviderUnavailable,
    scrub,
)

# Fixed, so a stray ANTHROPIC_BASE_URL in the server's environment can never
# send a user's key somewhere else.
API_BASE_URL = "https://api.anthropic.com"
OPENING_TURN = "Please begin."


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
        except anthropic.AuthenticationError as exc:
            raise ProviderAuthError("Anthropic rejected this API key", self._detail(exc)) from exc
        except anthropic.PermissionDeniedError as exc:
            raise ProviderAuthError("This Anthropic key is not allowed to do that", self._detail(exc)) from exc
        except anthropic.NotFoundError as exc:
            raise ProviderModelError(
                f"Anthropic does not offer the model '{self.model}' to this key", self._detail(exc)
            ) from exc
        except anthropic.RateLimitError as exc:
            raise ProviderRateLimited("Anthropic is rate limiting this key; try again shortly", self._detail(exc)) from exc
        except anthropic.BadRequestError as exc:
            raise ValidationError("Anthropic refused the request", self._detail(exc)) from exc
        except anthropic.APIStatusError as exc:
            if exc.status_code >= 500:
                raise ProviderUnavailable(f"Anthropic had a server error ({exc.status_code})", self._detail(exc)) from exc
            raise ValidationError(f"Anthropic refused the request ({exc.status_code})", self._detail(exc)) from exc
        except anthropic.APIConnectionError as exc:  # includes APITimeoutError
            raise ProviderUnavailable("Could not reach Anthropic", self._detail(exc)) from exc
        finally:
            await client.close()

    def _detail(self, exc: Exception) -> str:
        return scrub(getattr(exc, "message", None) or str(exc), self._api_key)

    async def list_models(self) -> list[ModelOption]:
        async with self._client() as client:
            return [ModelOption(id=m.id, name=m.display_name) async for m in client.models.list(limit=100)]

    def _request(self, messages: Sequence[ChatMessage], max_tokens: int) -> dict[str, Any]:
        system = "\n\n".join(m.content for m in messages if m.role == "system")
        turns = [{"role": m.role, "content": m.content} for m in messages if m.role != "system"]
        # The Messages API wants the conversation to open with the user. An
        # interviewer usually speaks first, so give it a neutral opening turn.
        if not turns or turns[0]["role"] != "user":
            turns.insert(0, {"role": "user", "content": OPENING_TURN})
        request: dict[str, Any] = {"model": self.model, "max_tokens": max_tokens, "messages": turns}
        if system:
            request["system"] = system
        return request

    def _check(self, message: Any) -> None:
        if message.stop_reason == "refusal":
            category = getattr(message.stop_details, "category", None) if message.stop_details else None
            raise ProviderRefusal("Claude declined to answer", f"category: {category}" if category else None)

    async def complete(self, messages: Sequence[ChatMessage], *, max_tokens: int) -> str:
        async with self._client() as client:
            async with client.messages.stream(**self._request(messages, max_tokens)) as stream:
                message = await stream.get_final_message()
        self._check(message)
        text = "".join(block.text for block in message.content if block.type == "text")
        if not text:
            raise ProviderUnavailable("Claude returned an empty reply")
        return text

    async def stream(self, messages: Sequence[ChatMessage], *, max_tokens: int) -> AsyncIterator[str]:
        async with self._client() as client:
            async with client.messages.stream(**self._request(messages, max_tokens)) as stream:
                async for text in stream.text_stream:
                    yield text
                message = await stream.get_final_message()
        self._check(message)
