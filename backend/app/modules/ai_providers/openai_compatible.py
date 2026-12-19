"""Adapter for every provider that speaks the OpenAI chat-completions protocol.

Plain HTTP on purpose: the protocol is small, and one client then serves
OpenAI, Groq, Gemini, OpenRouter and any self-hosted server alike.

Retries are short and bounded because a person is waiting mid-interview:
throttling and server errors are retried twice, honouring Retry-After up to a
few seconds; an exhausted quota is never retried. A stream is only retried
before its first byte, so no reply text is ever sent twice.
"""

import asyncio
import json
import random
from contextlib import asynccontextmanager
from typing import Any, AsyncIterator, Awaitable, Callable, Optional, Sequence

import httpx

from app.core.exceptions import ValidationError
from app.core.url_guard import ensure_public_url
from app.modules.ai_providers.base import (
    ChatMessage,
    ChatResult,
    FinishReason,
    ModelOption,
    ProviderAuthError,
    ProviderContextTooLarge,
    ProviderListingUnavailable,
    ProviderModelError,
    ProviderOutputLimit,
    ProviderPermissionError,
    ProviderQuotaExceeded,
    ProviderRateLimited,
    ProviderRefusal,
    ProviderUnavailable,
    StreamEvent,
    Usage,
    is_chat_model,
    looks_like_context,
    looks_like_output_limit,
    looks_like_quota,
    normalize_messages,
    scrub,
)
from app.modules.ai_providers.registry import ProviderSpec

# A long reply arrives in one piece after the model finishes, so allow for it.
DEFAULT_TIMEOUT = httpx.Timeout(180.0, connect=10.0)
MAX_ATTEMPTS = 3
MAX_RETRY_WAIT_SECONDS = 8.0
RETRY_STATUSES = {429, 500, 502, 503, 504, 529}


class OpenAICompatibleProvider:
    def __init__(
        self,
        spec: ProviderSpec,
        *,
        api_key: str,
        base_url: str,
        model: str = "",
        allow_private: bool = False,
        transport: Optional[httpx.AsyncBaseTransport] = None,
        timeout: httpx.Timeout = DEFAULT_TIMEOUT,
        sleep: Callable[[float], Awaitable[None]] = asyncio.sleep,
    ):
        self.spec = spec
        self.provider = spec.id
        self.model = model
        self._api_key = api_key
        self._base_url = base_url
        self._allow_private = allow_private
        self._transport = transport
        self._timeout = timeout
        self._sleep = sleep

    # -- transport -----------------------------------------------------------

    @asynccontextmanager
    async def _client(self) -> AsyncIterator[httpx.AsyncClient]:
        base_url = self._base_url
        if self.spec.custom_base_url:
            # Re-checked on every use, not only when the key was saved.
            base_url = await ensure_public_url(base_url, allow_private=self._allow_private)
        async with httpx.AsyncClient(
            base_url=base_url,
            headers={"Authorization": f"Bearer {self._api_key}"},
            timeout=self._timeout,
            transport=self._transport,
            follow_redirects=False,
        ) as client:
            try:
                yield client
            except httpx.TimeoutException as exc:
                raise ProviderUnavailable(f"{self.spec.name} did not respond in time") from exc
            except httpx.HTTPError as exc:
                raise ProviderUnavailable(
                    f"Could not reach {self.spec.name}", scrub(str(exc), self._api_key)
                ) from exc

    async def _send(
        self, client: httpx.AsyncClient, method: str, path: str, *, during: str,
        body: Optional[dict] = None, stream: bool = False,
    ) -> httpx.Response:
        """Send with bounded retries; returns a successful response or raises."""
        for attempt in range(MAX_ATTEMPTS):
            last = attempt == MAX_ATTEMPTS - 1
            try:
                response = await client.send(client.build_request(method, path, json=body), stream=stream)
            except (httpx.ConnectError, httpx.ConnectTimeout, httpx.RemoteProtocolError):
                if last:
                    raise
                await self._sleep(_backoff(attempt))
                continue
            if response.is_success:
                return response
            await response.aread()
            wait = self._retry_wait(response, attempt)
            if last or wait is None:
                await response.aclose()
                self._raise_for_status(response, during=during)
            await response.aclose()
            await self._sleep(wait)
        raise AssertionError("unreachable")

    def _retry_wait(self, response: httpx.Response, attempt: int) -> Optional[float]:
        if response.status_code not in RETRY_STATUSES or looks_like_quota(_error_text(response)):
            return None
        retry_after = _retry_after_seconds(response)
        if retry_after is None:
            return _backoff(attempt)
        # A long wait means a hard limit; say so instead of stalling the interview.
        return retry_after if retry_after <= MAX_RETRY_WAIT_SECONDS else None

    def _raise_for_status(self, response: httpx.Response, *, during: str) -> None:
        status = response.status_code
        message = _error_text(response)
        detail = scrub(message, self._api_key)
        name = self.spec.name
        if status == 402 or looks_like_quota(message):
            raise ProviderQuotaExceeded(
                f"Your {name} account is out of credit or over its quota", detail or "Add credit, then try again"
            )
        if status == 401:
            raise ProviderAuthError(f"{name} rejected this API key", detail)
        if status == 403:
            raise ProviderPermissionError(f"This {name} key is not allowed to do that", detail)
        if status == 400 and looks_like_output_limit(message):
            raise ProviderOutputLimit(f"This {name} model cannot write a reply that long", detail)
        if status == 413 or looks_like_context(message):
            raise ProviderContextTooLarge(f"The request is too long for this {name} model or plan", detail)
        if status == 429:
            raise ProviderRateLimited(f"{name} is rate limiting this key; try again shortly", detail)
        if status == 404:
            if during == "chat":
                raise ProviderModelError(f"{name} does not offer the model '{self.model}' to this key", detail)
            if during == "models":
                raise ProviderListingUnavailable(f"{name} does not list models at this address", detail)
            raise ValidationError(f"No OpenAI-compatible API found at {self._base_url}", detail)
        if 300 <= status < 400:
            raise ProviderUnavailable(f"{name} answered with a redirect, which is not followed", detail)
        if status >= 500:
            raise ProviderUnavailable(f"{name} had a server error ({status})", detail)
        if during == "chat" and "model" in message.lower():
            raise ProviderModelError(f"{name} cannot use the model '{self.model}'", detail)
        raise ValidationError(f"{name} refused the request ({status})", detail)

    # -- operations ----------------------------------------------------------

    async def list_models(self) -> list[ModelOption]:
        async with self._client() as client:
            if self.spec.key_check_path != "/models":
                await self._send(client, "GET", self.spec.key_check_path, during="key")
            response = await self._send(client, "GET", "/models", during="models")
            try:
                items = response.json().get("data", [])
            except (ValueError, AttributeError) as exc:
                raise ProviderListingUnavailable(f"{self.spec.name} returned a model list that could not be read") from exc
        models: dict[str, ModelOption] = {}
        for item in items:
            if not isinstance(item, dict):
                continue
            model_id = str(item.get("id", "")).removeprefix("models/")
            if model_id and is_chat_model(model_id):
                models[model_id] = ModelOption(
                    id=model_id,
                    name=item.get("name") or item.get("display_name"),
                    context_window=_int(item.get("context_window") or item.get("context_length")),
                )
        return sorted(models.values(), key=lambda m: m.id)

    def _body(
        self, messages: Sequence[ChatMessage], max_tokens: int, stream: bool, json_output: bool = False
    ) -> dict[str, Any]:
        body: dict[str, Any] = {
            "model": self.model,
            "messages": [{"role": m.role, "content": m.content} for m in normalize_messages(messages)],
            self.spec.max_tokens_field: max_tokens,
            "stream": stream,
        }
        if json_output and self.spec.json_mode:
            body["response_format"] = {"type": "json_object"}
        if stream and self.spec.stream_usage:
            body["stream_options"] = {"include_usage": True}
        return body

    async def complete(
        self, messages: Sequence[ChatMessage], *, max_tokens: int, json_output: bool = False
    ) -> ChatResult:
        async with self._client() as client:
            response = await self._send(
                client, "POST", "/chat/completions", during="chat", body=self._body(messages, max_tokens, False, json_output)
            )
            try:
                data = response.json()
                choice = data["choices"][0]
            except (ValueError, KeyError, IndexError, TypeError) as exc:
                raise ProviderUnavailable(f"{self.spec.name} returned a reply that could not be read") from exc
        finish = choice.get("finish_reason")
        if finish == "content_filter":
            raise ProviderRefusal(f"{self.spec.name} declined to answer")
        return ChatResult(
            text=(choice.get("message") or {}).get("content") or "",
            finish_reason=_finish(finish),
            usage=_usage(data.get("usage")),
        )

    async def stream(self, messages: Sequence[ChatMessage], *, max_tokens: int) -> AsyncIterator[StreamEvent]:
        async with self._client() as client:
            response = await self._send(
                client, "POST", "/chat/completions", during="chat",
                body=self._body(messages, max_tokens, True), stream=True,
            )
            finish: Optional[str] = None
            usage: Optional[Usage] = None
            try:
                async for line in response.aiter_lines():
                    if not line.startswith("data:"):
                        continue  # blank lines and ": keep-alive" comments
                    payload = line[len("data:"):].strip()
                    if payload == "[DONE]":
                        break
                    try:
                        event = json.loads(payload)
                    except ValueError as exc:
                        raise ProviderUnavailable(f"{self.spec.name} sent a reply that could not be read") from exc
                    if "error" in event:
                        message = str(event["error"])
                        if looks_like_quota(message):
                            raise ProviderQuotaExceeded(f"Your {self.spec.name} account ran out of credit mid-reply")
                        raise ProviderUnavailable(
                            f"{self.spec.name} stopped mid-reply", scrub(message, self._api_key)
                        )
                    usage = _usage(event.get("usage")) or usage
                    for choice in event.get("choices") or []:
                        finish = choice.get("finish_reason") or finish
                        if finish == "content_filter":
                            raise ProviderRefusal(f"{self.spec.name} declined to answer")
                        text = (choice.get("delta") or {}).get("content")
                        if text:
                            yield StreamEvent(text=text)
            finally:
                # Also runs when the listener goes away, which stops the
                # provider generating (and billing) tokens nobody will read.
                await response.aclose()
        yield StreamEvent(finish_reason=_finish(finish), usage=usage)


def _finish(reason: Optional[str]) -> FinishReason:
    if reason in ("stop", "eos", "end_turn", None):
        return "stop"
    if reason in ("length", "max_tokens"):
        return "length"
    return "other"


def _usage(raw: Any) -> Optional[Usage]:
    if not isinstance(raw, dict):
        return None
    return Usage(input_tokens=_int(raw.get("prompt_tokens")), output_tokens=_int(raw.get("completion_tokens")))


def _int(value: Any) -> Optional[int]:
    try:
        return int(value) if value is not None else None
    except (TypeError, ValueError):
        return None


def _backoff(attempt: int) -> float:
    return 0.5 * (2 ** attempt) + random.uniform(0, 0.25)


def _retry_after_seconds(response: httpx.Response) -> Optional[float]:
    value = response.headers.get("retry-after")
    if not value:
        return None
    try:
        return max(0.0, float(value))
    except ValueError:
        return None


def _error_text(response: httpx.Response) -> str:
    try:
        body = response.json()
    except ValueError:
        return response.text
    if isinstance(body, dict):
        error = body.get("error", body)
        if isinstance(error, dict):
            parts = [str(error.get(k)) for k in ("message", "code", "type") if error.get(k)]
            return " | ".join(parts) or str(error)
        return str(error)
    return str(body)
