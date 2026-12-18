"""Bring-your-own-key building blocks, with no database and no network.

Provider HTTP traffic goes to mock transports, so these tests check what the
adapters send and how they read every kind of answer, without a real key.
"""

import json

import anthropic
import httpx
import httpx2
import pytest
from cryptography.fernet import Fernet

from app.config import settings
from app.core.crypto import decrypt_secret, encrypt_secret, load_fernet, secret_hint
from app.core.exceptions import ConfigurationError, ValidationError, get_http_status_code
from app.core.url_guard import ensure_public_url, normalize_base_url
from app.modules.ai_providers.anthropic_provider import AnthropicProvider
from app.modules.ai_providers.base import (
    ChatMessage,
    ModelOption,
    ProviderAuthError,
    ProviderModelError,
    ProviderRateLimited,
    ProviderRefusal,
    ProviderUnavailable,
)
from app.modules.ai_providers.openai_compatible import OpenAICompatibleProvider
from app.modules.ai_providers.registry import PROVIDERS, get_provider_spec
from app.modules.ai_providers.service import choose_model, resolve_base_url

KEY = "sk-test-0123456789abcdef"
CHAT = [ChatMessage("system", "You are an interviewer."), ChatMessage("user", "Hi")]


@pytest.fixture
def encryption_key(monkeypatch):
    key = Fernet.generate_key().decode()
    monkeypatch.setattr(settings, "CREDENTIALS_ENCRYPTION_KEY", key)
    return key


# --- Encryption at rest -------------------------------------------------------


def test_secret_round_trips_and_is_not_stored_in_clear(encryption_key):
    token = encrypt_secret(KEY)
    assert KEY not in token
    assert decrypt_secret(token) == KEY


def test_rotated_key_still_decrypts_secrets_saved_under_the_old_one(monkeypatch, encryption_key):
    token = encrypt_secret(KEY)
    new_key = Fernet.generate_key().decode()
    monkeypatch.setattr(settings, "CREDENTIALS_ENCRYPTION_KEY", f"{new_key},{encryption_key}")
    assert decrypt_secret(token) == KEY


def test_tampered_or_foreign_secret_fails_loudly(monkeypatch, encryption_key):
    token = encrypt_secret(KEY)
    monkeypatch.setattr(settings, "CREDENTIALS_ENCRYPTION_KEY", Fernet.generate_key().decode())
    with pytest.raises(ConfigurationError):
        decrypt_secret(token)


@pytest.mark.parametrize("setting", ["", "not-a-fernet-key", " , "])
def test_missing_or_malformed_encryption_key_is_refused(setting):
    with pytest.raises(ConfigurationError):
        load_fernet(setting)


def test_hint_shows_only_the_last_four_characters_of_real_keys():
    assert secret_hint(KEY) == "cdef"
    assert secret_hint("short") == ""


# --- Outbound URL guard -------------------------------------------------------


@pytest.mark.parametrize(
    "url",
    [
        "http://api.example.com/v1",
        "ftp://api.example.com",
        "https://user:pass@api.example.com/v1",
        "https://api.example.com/v1?x=1",
        "https:///v1",
    ],
)
def test_malformed_or_unsafe_base_urls_are_refused(url):
    with pytest.raises(ValidationError):
        normalize_base_url(url, allow_private=False)


def test_base_url_loses_its_trailing_slash():
    assert normalize_base_url("https://api.example.com/v1/", allow_private=False) == "https://api.example.com/v1"


@pytest.mark.parametrize(
    "url",
    [
        "https://127.0.0.1/v1",
        "https://localhost/v1",
        "https://10.0.0.5/v1",
        "https://192.168.1.10/v1",
        "https://169.254.169.254/latest",  # cloud metadata
        "https://[::1]/v1",
        "https://[::ffff:127.0.0.1]/v1",
        "https://0.0.0.0/v1",
    ],
)
async def test_base_urls_into_private_networks_are_refused(url):
    with pytest.raises(ValidationError, match="public address"):
        await ensure_public_url(url, allow_private=False)


async def test_public_address_is_allowed():
    assert await ensure_public_url("https://8.8.8.8/v1", allow_private=False) == "https://8.8.8.8/v1"


async def test_self_hosted_installs_can_allow_a_local_model_server():
    url = "http://localhost:11434/v1"
    assert await ensure_public_url(url, allow_private=True) == url


# --- Registry and model choice ------------------------------------------------


def test_every_provider_has_a_base_url_unless_the_user_supplies_one():
    for spec in PROVIDERS.values():
        assert spec.custom_base_url or spec.default_base_url


def test_unknown_provider_is_refused():
    with pytest.raises(ValidationError):
        get_provider_spec("made-up")


async def test_known_providers_keep_their_own_base_url():
    spec = get_provider_spec("openai")
    assert await resolve_base_url(spec, None) == "https://api.openai.com/v1"
    assert await resolve_base_url(spec, "https://api.openai.com/v1/") == "https://api.openai.com/v1"
    with pytest.raises(ValidationError, match="fixed"):
        await resolve_base_url(spec, "https://evil.example.com/v1")


async def test_custom_provider_needs_a_base_url():
    with pytest.raises(ValidationError):
        await resolve_base_url(get_provider_spec("openai_compatible"), None)


def test_model_choice_prefers_the_request_then_a_suggestion_then_the_first_listed():
    spec = get_provider_spec("anthropic")
    available = [ModelOption("claude-haiku-5-5"), ModelOption("claude-sonnet-5-5")]
    assert choose_model(spec, "claude-haiku-5-5", available) == "claude-haiku-5-5"
    assert choose_model(spec, None, available) == "claude-sonnet-5-5"
    assert choose_model(get_provider_spec("groq"), None, [ModelOption("b"), ModelOption("a")]) == "b"
    with pytest.raises(ProviderModelError):
        choose_model(spec, "not-offered", available)
    # A server that lists nothing: trust the user's model, but one must be named.
    assert choose_model(get_provider_spec("openai_compatible"), "llama3", []) == "llama3"
    with pytest.raises(ValidationError):
        choose_model(get_provider_spec("openai_compatible"), None, [])


def test_provider_errors_map_to_their_parent_status_codes():
    assert get_http_status_code(ProviderAuthError("x")) == 422
    assert get_http_status_code(ProviderRateLimited("x")) == 429
    assert get_http_status_code(ProviderUnavailable("x")) == 502


# --- OpenAI-compatible adapter ------------------------------------------------


def openai_provider(provider_id, handler, model="m1", base_url=None):
    spec = get_provider_spec(provider_id)
    return OpenAICompatibleProvider(
        spec,
        api_key=KEY,
        base_url=base_url or spec.default_base_url,
        model=model,
        transport=httpx.MockTransport(handler),
    )


async def test_listing_models_checks_the_key_and_tidies_the_ids():
    seen = []

    def handler(request):
        seen.append(request)
        return httpx.Response(200, json={"data": [{"id": "models/gemini-pro"}, {"id": "a-model"}, {"id": ""}]})

    models = await openai_provider("gemini", handler).list_models()
    assert [m.id for m in models] == ["a-model", "gemini-pro"]
    assert seen[0].headers["authorization"] == f"Bearer {KEY}"
    assert str(seen[0].url).startswith("https://generativelanguage.googleapis.com/")


async def test_openrouter_key_is_checked_on_an_endpoint_that_needs_it():
    paths = []

    def handler(request):
        paths.append(request.url.path)
        return httpx.Response(200, json={"data": [{"id": "x/y"}]})

    await openai_provider("openrouter", handler).list_models()
    assert paths == ["/api/v1/key", "/api/v1/models"]


async def test_rejected_key_never_echoes_the_key_back():
    def handler(request):
        return httpx.Response(401, json={"error": {"message": f"Incorrect API key provided: {KEY}"}})

    with pytest.raises(ProviderAuthError) as caught:
        await openai_provider("openai", handler).list_models()
    assert KEY not in str(caught.value)
    assert "[redacted]" in caught.value.detail


@pytest.mark.parametrize(
    "status, error",
    [(429, ProviderRateLimited), (500, ProviderUnavailable), (302, ProviderUnavailable), (400, ValidationError)],
)
async def test_provider_failures_become_clear_errors(status, error):
    def handler(request):
        return httpx.Response(status, json={"error": "nope"}, headers={"location": "http://10.0.0.1/"})

    with pytest.raises(error):
        await openai_provider("groq", handler).complete(CHAT, max_tokens=10)


async def test_unknown_model_is_reported_as_such():
    def handler(request):
        return httpx.Response(404, json={"error": {"message": "model not found"}})

    with pytest.raises(ProviderModelError, match="m1"):
        await openai_provider("groq", handler).complete(CHAT, max_tokens=10)


async def test_unreachable_provider_is_reported_without_crashing():
    def handler(request):
        raise httpx.ConnectError("connection refused")

    with pytest.raises(ProviderUnavailable):
        await openai_provider("groq", handler).list_models()


@pytest.mark.parametrize("provider_id, field", [("openai", "max_completion_tokens"), ("groq", "max_tokens")])
async def test_completion_sends_the_conversation_and_reads_the_reply(provider_id, field):
    bodies = []

    def handler(request):
        bodies.append(json.loads(request.content))
        return httpx.Response(200, json={"choices": [{"message": {"content": "Hello!"}, "finish_reason": "stop"}]})

    assert await openai_provider(provider_id, handler).complete(CHAT, max_tokens=50) == "Hello!"
    body = bodies[0]
    assert body["model"] == "m1" and body[field] == 50 and body["stream"] is False
    assert body["messages"][0] == {"role": "system", "content": "You are an interviewer."}
    assert "temperature" not in body


async def test_filtered_reply_is_a_refusal():
    def handler(request):
        return httpx.Response(200, json={"choices": [{"message": {"content": ""}, "finish_reason": "content_filter"}]})

    with pytest.raises(ProviderRefusal):
        await openai_provider("openai", handler).complete(CHAT, max_tokens=50)


async def test_streaming_yields_the_reply_piece_by_piece():
    chunks = ["Tell", " me", " about", " yourself."]
    sse = "".join(
        f"data: {json.dumps({'choices': [{'delta': {'content': c}}]})}\n\n" for c in chunks
    ) + "data: [DONE]\n\n"

    def handler(request):
        assert json.loads(request.content)["stream"] is True
        return httpx.Response(200, text=sse, headers={"content-type": "text/event-stream"})

    pieces = [p async for p in openai_provider("groq", handler).stream(CHAT, max_tokens=50)]
    assert pieces == chunks


async def test_streaming_reports_a_rejected_key():
    def handler(request):
        return httpx.Response(401, json={"error": {"message": "bad key"}})

    with pytest.raises(ProviderAuthError):
        _ = [p async for p in openai_provider("groq", handler).stream(CHAT, max_tokens=50)]


async def test_custom_endpoint_into_a_private_network_is_refused_before_any_request():
    calls = []

    def handler(request):
        calls.append(request)
        return httpx.Response(200, json={"data": []})

    provider = openai_provider("openai_compatible", handler, base_url="https://127.0.0.1/v1")
    with pytest.raises(ValidationError, match="public address"):
        await provider.list_models()
    assert calls == []


# --- Anthropic adapter (official SDK) -----------------------------------------

ANTHROPIC_KEY = "sk-ant-test-0123456789abcdef"


def anthropic_provider(handler, model="claude-opus-5-5"):
    return AnthropicProvider(
        api_key=ANTHROPIC_KEY,
        model=model,
        max_retries=0,
        http_client=anthropic.DefaultAsyncHttpxClient(transport=httpx2.MockTransport(handler)),
    )


def message_stream(text_parts, stop_reason="end_turn", stop_details=None):
    """A Messages API server-sent event stream for the given reply."""
    events = [
        ("message_start", {"type": "message_start", "message": {
            "id": "msg_1", "type": "message", "role": "assistant", "model": "claude-opus-5-5",
            "content": [], "stop_reason": None, "stop_sequence": None,
            "usage": {"input_tokens": 10, "output_tokens": 0}}}),
        ("content_block_start", {"type": "content_block_start", "index": 0,
                                 "content_block": {"type": "text", "text": ""}}),
    ]
    for part in text_parts:
        events.append(("content_block_delta", {"type": "content_block_delta", "index": 0,
                                               "delta": {"type": "text_delta", "text": part}}))
    events.append(("content_block_stop", {"type": "content_block_stop", "index": 0}))
    events.append(("message_delta", {"type": "message_delta",
                                     "delta": {"stop_reason": stop_reason, "stop_sequence": None,
                                               "stop_details": stop_details},
                                     "usage": {"output_tokens": 5}}))
    events.append(("message_stop", {"type": "message_stop"}))
    body = "".join(f"event: {name}\ndata: {json.dumps(data)}\n\n" for name, data in events)
    return httpx2.Response(200, text=body, headers={"content-type": "text/event-stream"})


async def test_anthropic_key_check_lists_models_with_the_users_key():
    seen = []

    def handler(request):
        seen.append(request)
        return httpx2.Response(200, json={
            "data": [{"id": "claude-opus-5-5", "type": "model", "display_name": "Claude Opus 5.5",
                      "created_at": "2026-01-01T00:00:00Z"}],
            "has_more": False, "first_id": "claude-opus-5-5", "last_id": "claude-opus-5-5"})

    models = await anthropic_provider(handler).list_models()
    assert models == [ModelOption("claude-opus-5-5", "Claude Opus 5.5")]
    assert str(seen[0].url).startswith("https://api.anthropic.com/v1/models")
    assert ANTHROPIC_KEY in seen[0].headers.get("authorization", "") + seen[0].headers.get("x-api-key", "")


async def test_anthropic_rejected_key_is_reported_without_the_key():
    def handler(request):
        return httpx2.Response(401, json={"type": "error", "error": {
            "type": "authentication_error", "message": f"invalid x-api-key {ANTHROPIC_KEY}"}})

    with pytest.raises(ProviderAuthError) as caught:
        await anthropic_provider(handler).list_models()
    assert ANTHROPIC_KEY not in str(caught.value)


@pytest.mark.parametrize(
    "status, error_type, error",
    [
        (404, "not_found_error", ProviderModelError),
        (429, "rate_limit_error", ProviderRateLimited),
        (529, "overloaded_error", ProviderUnavailable),
        (400, "invalid_request_error", ValidationError),
    ],
)
async def test_anthropic_failures_become_clear_errors(status, error_type, error):
    def handler(request):
        return httpx2.Response(status, json={"type": "error", "error": {"type": error_type, "message": "no"}})

    with pytest.raises(error):
        await anthropic_provider(handler).complete(CHAT, max_tokens=50)


async def test_anthropic_request_moves_system_text_out_and_sends_no_sampling_params():
    bodies = []

    def handler(request):
        bodies.append(json.loads(request.content))
        return message_stream(["Welcome", " to the interview."])

    messages = [ChatMessage("system", "Be brief."), ChatMessage("assistant", "Hello, I'm your interviewer.")]
    reply = await anthropic_provider(handler).complete(messages, max_tokens=200)

    assert reply == "Welcome to the interview."
    body = bodies[0]
    assert body["system"] == "Be brief."
    assert body["model"] == "claude-opus-5-5" and body["max_tokens"] == 200
    # The conversation must open with the user, so a neutral turn goes first.
    assert body["messages"][0]["role"] == "user"
    assert body["messages"][1] == {"role": "assistant", "content": "Hello, I'm your interviewer."}
    assert not {"temperature", "top_p", "top_k"} & body.keys()


async def test_anthropic_streams_the_reply():
    def handler(request):
        return message_stream(["Tell", " me", " more."])

    pieces = [p async for p in anthropic_provider(handler).stream(CHAT, max_tokens=50)]
    assert "".join(pieces) == "Tell me more."


async def test_anthropic_refusal_is_raised_not_returned_as_an_answer():
    def handler(request):
        return message_stream([], stop_reason="refusal",
                              stop_details={"type": "refusal", "category": "cyber", "explanation": None})

    with pytest.raises(ProviderRefusal):
        await anthropic_provider(handler).complete(CHAT, max_tokens=50)
