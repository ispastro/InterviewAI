"""Adapter for every provider that speaks the OpenAI chat-completions protocol.

Plain HTTP on purpose: the protocol is small, and one client then serves
OpenAI, Groq, Gemini, OpenRouter and any self-hosted server alike.
"""

import json
from contextlib import asynccontextmanager
from typing import Any, AsyncIterator, Optional, Sequence

import httpx

from app.core.exceptions import ValidationError
from app.core.url_guard import ensure_public_url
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
from app.modules.ai_providers.registry import ProviderSpec

DEFAULT_TIMEOUT = httpx.Timeout(60.0, connect=10.0)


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
    ):
        self.spec = spec
        self.provider = spec.id
        self.model = model
        self._api_key = api_key
        self._base_url = base_url
        self._allow_private = allow_private
        self._transport = transport
        self._timeout = timeout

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

    def _raise_for_status(self, response: httpx.Response, *, during: str) -> None:
        if response.is_success:
            return
        status = response.status_code
        detail = scrub(_error_message(response), self._api_key)
        name = self.spec.name
        if status in (401, 403):
            raise ProviderAuthError(f"{name} rejected this API key", detail)
        if status == 429:
            raise ProviderRateLimited(f"{name} is rate limiting this key; try again shortly", detail)
        if status == 404:
            if during == "chat":
                raise ProviderModelError(f"{name} does not offer the model '{self.model}' to this key", detail)
            raise ValidationError(f"No OpenAI-compatible API found at {self._base_url}", detail)
        if 300 <= status < 400:
            raise ProviderUnavailable(f"{name} answered with a redirect, which is not followed", detail)
        if status >= 500:
            raise ProviderUnavailable(f"{name} had a server error ({status})", detail)
        raise ValidationError(f"{name} refused the request ({status})", detail)

    async def list_models(self) -> list[ModelOption]:
        async with self._client() as client:
            if self.spec.key_check_path != "/models":
                self._raise_for_status(await client.get(self.spec.key_check_path), during="key")
            response = await client.get("/models")
            self._raise_for_status(response, during="models")
            try:
                items = response.json().get("data", [])
            except (ValueError, AttributeError) as exc:
                raise ValidationError(f"{self.spec.name} returned a model list that could not be read") from exc
        models = {}
        for item in items:
            model_id = str(item.get("id", "")).removeprefix("models/")
            if model_id:
                models[model_id] = ModelOption(id=model_id, name=item.get("name") or item.get("display_name"))
        return sorted(models.values(), key=lambda m: m.id)

    def _body(self, messages: Sequence[ChatMessage], max_tokens: int, stream: bool) -> dict[str, Any]:
        return {
            "model": self.model,
            "messages": [{"role": m.role, "content": m.content} for m in messages],
            self.spec.max_tokens_field: max_tokens,
            "stream": stream,
        }

    async def complete(self, messages: Sequence[ChatMessage], *, max_tokens: int) -> str:
        async with self._client() as client:
            response = await client.post("/chat/completions", json=self._body(messages, max_tokens, False))
            self._raise_for_status(response, during="chat")
            try:
                choice = response.json()["choices"][0]
            except (ValueError, KeyError, IndexError, TypeError) as exc:
                raise ProviderUnavailable(f"{self.spec.name} returned a reply that could not be read") from exc
        if choice.get("finish_reason") == "content_filter":
            raise ProviderRefusal(f"{self.spec.name} declined to answer")
        content = (choice.get("message") or {}).get("content")
        if not content:
            raise ProviderUnavailable(f"{self.spec.name} returned an empty reply")
        return content

    async def stream(self, messages: Sequence[ChatMessage], *, max_tokens: int) -> AsyncIterator[str]:
        async with self._client() as client:
            request = client.build_request("POST", "/chat/completions", json=self._body(messages, max_tokens, True))
            response = await client.send(request, stream=True)
            try:
                if not response.is_success:
                    await response.aread()
                    self._raise_for_status(response, during="chat")
                async for line in response.aiter_lines():
                    if not line.startswith("data:"):
                        continue
                    payload = line[len("data:"):].strip()
                    if payload == "[DONE]":
                        break
                    try:
                        event = json.loads(payload)
                    except ValueError as exc:
                        raise ProviderUnavailable(f"{self.spec.name} sent a reply that could not be read") from exc
                    if "error" in event:
                        raise ProviderUnavailable(
                            f"{self.spec.name} stopped mid-reply", scrub(str(event["error"]), self._api_key)
                        )
                    for choice in event.get("choices", []):
                        if choice.get("finish_reason") == "content_filter":
                            raise ProviderRefusal(f"{self.spec.name} declined to answer")
                        text = (choice.get("delta") or {}).get("content")
                        if text:
                            yield text
            finally:
                await response.aclose()


def _error_message(response: httpx.Response) -> str:
    try:
        body = response.json()
    except ValueError:
        return response.text
    if isinstance(body, dict):
        error = body.get("error", body)
        if isinstance(error, dict):
            return str(error.get("message") or error)
        return str(error)
    return str(body)
