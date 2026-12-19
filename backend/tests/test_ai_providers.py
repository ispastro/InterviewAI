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
from app.core.exceptions import ConfigurationError, RateLimitError, ValidationError, get_http_status_code
from app.core.rate_limit import SlidingWindowLimiter
from app.core.url_guard import ensure_public_url, normalize_base_url
from app.modules.ai_providers.anthropic_provider import AnthropicProvider
from app.modules.ai_providers.base import (
    ChatMessage,
    ChatResult,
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
    normalize_messages,
)
from app.modules.ai_providers.keys import clean_api_key, detect_provider
from app.modules.ai_providers.openai_compatible import OpenAICompatibleProvider
from app.modules.ai_providers.registry import PROVIDERS, get_provider_spec
from app.modules.ai_providers.service import (
    discover_models,
    prepare_key,
    require_model,
    resolve_base_url,
    status_for,
    suggest_model,
)
from app.models import CredentialStatus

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


# --- Pasted keys --------------------------------------------------------------


@pytest.mark.parametrize(
    "pasted",
    [
        KEY,
        f"  {KEY}\n",
        f'"{KEY}"',
        f"Bearer {KEY}",
        f"OPENAI_API_KEY={KEY}",
        f"export OPENAI_API_KEY='{KEY}'",
    ],
)
def test_pasted_keys_are_tidied(pasted):
    assert clean_api_key(pasted) == KEY


def test_keys_are_recognised_by_their_distinctive_prefixes():
    assert detect_provider("sk-ant-api03-xyz") == "anthropic"
    assert detect_provider("sk-or-v1-xyz") == "openrouter"
    assert detect_provider("gsk_xyz") == "groq"
    assert detect_provider("AIzaSyXyz") == "gemini"
    # Plain sk- is shared by OpenAI and many compatible vendors.
    assert detect_provider("sk-proj-xyz") is None


@pytest.mark.parametrize(
    "provider_id, key, message",
    [
        ("openai", "sk-ant-api03-0123456789abcdef", "looks like it is for Anthropic"),
        ("anthropic", "sk-proj-0123456789abcdef", "does not look like a key for Anthropic"),
        ("groq", "AIzaSy0123456789abcdef", "looks like it is for Google Gemini"),
    ],
)
def test_a_key_pasted_under_the_wrong_provider_is_caught_before_any_call(provider_id, key, message):
    with pytest.raises(ProviderAuthError, match=message):
        prepare_key(get_provider_spec(provider_id), key)


def test_keys_that_could_belong_to_anyone_are_accepted():
    assert prepare_key(get_provider_spec("openai"), KEY) == KEY
    assert prepare_key(get_provider_spec("openai_compatible"), "gsk_whatever-proxy-key") == "gsk_whatever-proxy-key"
    with pytest.raises(ValidationError):
        prepare_key(get_provider_spec("openai"), "two words")


# --- Messages and models ------------------------------------------------------


def test_messages_are_normalized_for_strict_chat_templates():
    messages = [
        ChatMessage("user", "Hi"),
        ChatMessage("system", "Be brief."),
        ChatMessage("user", "Ready?"),
        ChatMessage("assistant", "  "),
        ChatMessage("system", "Be kind."),
        ChatMessage("assistant", "Yes."),
    ]
    assert normalize_messages(messages) == [
        ChatMessage("system", "Be brief.\n\nBe kind."),
        ChatMessage("user", "Hi\n\nReady?"),
        ChatMessage("assistant", "Yes."),
    ]


@pytest.mark.parametrize(
    "model_id, chat",
    [
        ("gpt-4.1", True), ("llama-3.3-70b-versatile", True), ("claude-opus-5-5", True),
        ("llama-3.2-90b-vision-preview", True),
        ("text-embedding-3-small", False), ("whisper-large-v3", False), ("tts-1", False),
        ("dall-e-3", False), ("omni-moderation-latest", False), ("meta-llama/llama-guard-4-12b", False),
        ("gpt-4o-realtime-preview", False), ("babbage-002", False), ("imagen-3.0", False),
        ("canopylabs/orpheus-v1-english", False), ("playai-tts", False),
    ],
)
def test_only_models_that_can_hold_a_conversation_are_offered(model_id, chat):
    assert is_chat_model(model_id) is chat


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


def test_model_is_never_guessed_from_a_long_list():
    anthropic_spec, groq = get_provider_spec("anthropic"), get_provider_spec("groq")
    claude = [ModelOption("claude-haiku-5-5"), ModelOption("claude-sonnet-5-5")]
    assert require_model(anthropic_spec, "claude-haiku-5-5", claude) == "claude-haiku-5-5"
    assert require_model(anthropic_spec, None, claude) == "claude-sonnet-5-5"  # a suggestion is offered
    assert require_model(groq, None, [ModelOption("only-one")]) == "only-one"
    with pytest.raises(ValidationError, match="Choose a model"):
        require_model(groq, None, [ModelOption("a"), ModelOption("b")])
    with pytest.raises(ProviderModelError):
        require_model(anthropic_spec, "not-offered", claude)
    # A key that cannot list models: the user's choice is trusted, the probe decides.
    assert require_model(groq, "llama3", None) == "llama3"
    assert suggest_model(groq, None) is None


def test_groq_preselects_a_strong_chat_model_not_the_first_listed():
    groq = get_provider_spec("groq")
    listed = [ModelOption("allam-2-7b"), ModelOption("llama-3.3-70b-versatile"), ModelOption("openai/gpt-oss-120b")]
    assert suggest_model(groq, listed) == "openai/gpt-oss-120b"
    assert suggest_model(groq, listed[:2]) == "llama-3.3-70b-versatile"


async def test_keys_that_may_chat_but_not_list_are_not_rejected():
    class Restricted:
        async def list_models(self):
            raise ProviderPermissionError("no list permission")

    class NoListing:
        async def list_models(self):
            raise ProviderListingUnavailable("no /models")

    assert await discover_models(Restricted()) is None
    assert await discover_models(NoListing()) is None


def test_failures_say_what_to_tell_the_user():
    assert status_for(ProviderQuotaExceeded("x")) is CredentialStatus.NO_CREDIT
    assert status_for(ProviderAuthError("x")) is CredentialStatus.INVALID_KEY
    assert status_for(ProviderPermissionError("x")) is CredentialStatus.INVALID_KEY
    assert status_for(ProviderModelError("x")) is CredentialStatus.MODEL_UNAVAILABLE
    assert status_for(ProviderRateLimited("x")) is None  # passing trouble changes nothing
    assert status_for(ProviderUnavailable("x")) is None


def test_provider_errors_map_to_their_parent_status_codes():
    assert get_http_status_code(ProviderAuthError("x")) == 422
    assert get_http_status_code(ProviderQuotaExceeded("x")) == 402
    assert get_http_status_code(ProviderRateLimited("x")) == 429
    assert get_http_status_code(ProviderUnavailable("x")) == 502


def test_rate_limiter_allows_a_burst_then_refuses_until_the_window_passes():
    now = [0.0]
    limiter = SlidingWindowLimiter(limit=2, window_seconds=60, clock=lambda: now[0])
    limiter.hit("u")
    limiter.hit("u")
    with pytest.raises(RateLimitError):
        limiter.hit("u")
    limiter.hit("someone-else")
    now[0] = 61
    limiter.hit("u")


# --- OpenAI-compatible adapter ------------------------------------------------


async def no_sleep(_seconds):
    return None


def openai_provider(provider_id, handler, model="m1", base_url=None, sleeps=None):
    spec = get_provider_spec(provider_id)

    async def record_sleep(seconds):
        if sleeps is not None:
            sleeps.append(seconds)

    return OpenAICompatibleProvider(
        spec,
        api_key=KEY,
        base_url=base_url or spec.default_base_url,
        model=model,
        transport=httpx.MockTransport(handler),
        sleep=record_sleep,
    )


def reply(text="Hello!", finish="stop", usage=None):
    body = {"choices": [{"message": {"content": text}, "finish_reason": finish}]}
    if usage:
        body["usage"] = usage
    return httpx.Response(200, json=body)


async def test_listing_models_keeps_chat_models_and_their_context_size():
    seen = []

    def handler(request):
        seen.append(request)
        return httpx.Response(200, json={"data": [
            {"id": "models/gemini-pro"},
            {"id": "llama-3.3-70b-versatile", "context_window": 131072},
            {"id": "whisper-large-v3"},
            {"id": ""},
        ]})

    models = await openai_provider("gemini", handler).list_models()
    assert models == [ModelOption("gemini-pro"), ModelOption("llama-3.3-70b-versatile", context_window=131072)]
    assert seen[0].headers["authorization"] == f"Bearer {KEY}"


async def test_openrouter_key_is_checked_on_an_endpoint_that_needs_it():
    paths = []

    def handler(request):
        paths.append(request.url.path)
        return httpx.Response(200, json={"data": [{"id": "x/y", "context_length": 8000}]})

    assert (await openai_provider("openrouter", handler).list_models())[0].context_window == 8000
    assert paths == ["/api/v1/key", "/api/v1/models"]


async def test_rejected_key_never_echoes_the_key_back():
    def handler(request):
        return httpx.Response(401, json={"error": {"message": f"Incorrect API key provided: {KEY}"}})

    with pytest.raises(ProviderAuthError) as caught:
        await openai_provider("openai", handler).list_models()
    assert KEY not in str(caught.value)
    assert "[redacted]" in caught.value.detail


async def test_a_key_without_list_permission_is_told_apart_from_a_bad_key():
    def handler(request):
        return httpx.Response(403, json={"error": {"message": "Missing scopes: api.model.read"}})

    with pytest.raises(ProviderPermissionError):
        await openai_provider("openai", handler).list_models()


async def test_an_account_out_of_credit_is_not_retried():
    calls = []

    def handler(request):
        calls.append(request)
        return httpx.Response(429, json={"error": {"message": "You exceeded your current quota",
                                                   "code": "insufficient_quota"}})

    with pytest.raises(ProviderQuotaExceeded):
        await openai_provider("openai", handler).complete(CHAT, max_tokens=10)
    assert len(calls) == 1


async def test_payment_required_is_reported_as_out_of_credit():
    def handler(request):
        return httpx.Response(402, json={"error": {"message": "Insufficient credits"}})

    with pytest.raises(ProviderQuotaExceeded):
        await openai_provider("openrouter", handler).complete(CHAT, max_tokens=10)


async def test_throttling_is_retried_briefly_then_succeeds():
    responses = [httpx.Response(429, json={"error": "slow down"}), httpx.Response(503), reply("Back.")]
    sleeps = []

    def handler(request):
        return responses.pop(0)

    result = await openai_provider("groq", handler, sleeps=sleeps).complete(CHAT, max_tokens=10)
    assert result.text == "Back."
    assert len(sleeps) == 2


async def test_retry_after_is_honoured_but_a_long_wait_is_not_sat_through():
    sleeps = []
    responses = [httpx.Response(429, headers={"retry-after": "2"}, json={"error": "x"}), reply()]
    await openai_provider("groq", lambda r: responses.pop(0), sleeps=sleeps).complete(CHAT, max_tokens=10)
    assert sleeps == [2.0]

    calls = []

    def handler(request):
        calls.append(request)
        return httpx.Response(429, headers={"retry-after": "120"}, json={"error": "daily limit"})

    with pytest.raises(ProviderRateLimited):
        await openai_provider("groq", handler).complete(CHAT, max_tokens=10)
    assert len(calls) == 1


async def test_a_provider_that_stays_down_is_reported_after_a_few_tries():
    calls = []

    def handler(request):
        calls.append(request)
        return httpx.Response(503, text="upstream unavailable")

    with pytest.raises(ProviderUnavailable):
        await openai_provider("groq", handler).complete(CHAT, max_tokens=10)
    assert len(calls) == 3


@pytest.mark.parametrize(
    "status, body, error",
    [
        (413, {"error": {"message": "Request too large for model on tokens per minute"}}, ProviderContextTooLarge),
        (400, {"error": {"message": "This model's maximum context length is 8192 tokens",
                         "code": "context_length_exceeded"}}, ProviderContextTooLarge),
        (404, {"error": {"message": "model not found"}}, ProviderModelError),
        (400, {"error": {"message": "The model `m1` does not support chat"}}, ProviderModelError),
        (302, {"error": "moved"}, ProviderUnavailable),
        (400, {"error": "bad request"}, ValidationError),
    ],
)
async def test_provider_failures_become_clear_errors(status, body, error):
    def handler(request):
        return httpx.Response(status, json=body, headers={"location": "http://10.0.0.1/"})

    with pytest.raises(error):
        await openai_provider("groq", handler).complete(CHAT, max_tokens=10)


async def test_unreachable_provider_is_reported_without_crashing():
    def handler(request):
        raise httpx.ConnectError("connection refused")

    with pytest.raises(ProviderUnavailable):
        await openai_provider("groq", handler).list_models()


@pytest.mark.parametrize("provider_id, field", [("openai", "max_completion_tokens"), ("groq", "max_tokens")])
async def test_completion_sends_the_conversation_and_reports_usage(provider_id, field):
    bodies = []

    def handler(request):
        bodies.append(json.loads(request.content))
        return reply("Hello!", usage={"prompt_tokens": 12, "completion_tokens": 3})

    result = await openai_provider(provider_id, handler).complete(CHAT, max_tokens=50)
    assert result == ChatResult("Hello!", "stop", Usage(12, 3))
    body = bodies[0]
    assert body["model"] == "m1" and body[field] == 50 and body["stream"] is False
    assert body["messages"][0] == {"role": "system", "content": "You are an interviewer."}
    assert "temperature" not in body


async def test_a_reply_cut_off_by_the_token_limit_is_marked_not_hidden():
    # Reasoning models can spend the whole budget thinking and return no text.
    result = await openai_provider("openai", lambda r: reply("", finish="length")).complete(CHAT, max_tokens=5)
    assert result.truncated and result.text == ""


async def test_filtered_reply_is_a_refusal():
    with pytest.raises(ProviderRefusal):
        await openai_provider("openai", lambda r: reply("", finish="content_filter")).complete(CHAT, max_tokens=50)


def sse(*events):
    return "".join(f"data: {json.dumps(e)}\n\n" for e in events) + "data: [DONE]\n\n"


async def test_streaming_yields_the_reply_then_how_it_ended():
    chunks = ["Tell", " me", " about", " yourself."]
    bodies = []

    def handler(request):
        bodies.append(json.loads(request.content))
        body = ": keep-alive\n\n" + sse(
            *[{"choices": [{"delta": {"content": c}}]} for c in chunks],
            {"choices": [{"delta": {}, "finish_reason": "stop"}]},
            {"choices": [], "usage": {"prompt_tokens": 20, "completion_tokens": 4}},
        )
        return httpx.Response(200, text=body, headers={"content-type": "text/event-stream"})

    events = [e async for e in openai_provider("openai", handler).stream(CHAT, max_tokens=50)]
    assert [e.text for e in events[:-1]] == chunks
    assert events[-1] == StreamEvent(finish_reason="stop", usage=Usage(20, 4))
    assert bodies[0]["stream_options"] == {"include_usage": True}


async def test_stream_options_are_only_sent_where_supported():
    bodies = []

    def handler(request):
        bodies.append(json.loads(request.content))
        return httpx.Response(200, text=sse({"choices": [{"delta": {"content": "x"}}]}))

    _ = [e async for e in openai_provider("groq", handler).stream(CHAT, max_tokens=50)]
    assert "stream_options" not in bodies[0]


async def test_streaming_reports_a_rejected_key_and_a_mid_stream_error():
    def rejected(request):
        return httpx.Response(401, json={"error": {"message": "bad key"}})

    with pytest.raises(ProviderAuthError):
        _ = [e async for e in openai_provider("groq", rejected).stream(CHAT, max_tokens=50)]

    def broke(request):
        return httpx.Response(200, text=sse({"choices": [{"delta": {"content": "Hi"}}]},
                                            {"error": {"message": "overloaded"}}))

    with pytest.raises(ProviderUnavailable, match="mid-reply"):
        _ = [e async for e in openai_provider("groq", broke).stream(CHAT, max_tokens=50)]


async def test_leaving_a_stream_early_closes_the_connection():
    closed = []

    class Body(httpx.AsyncByteStream):
        async def __aiter__(self):
            for word in ["One", " two", " three"]:
                yield f"data: {json.dumps({'choices': [{'delta': {'content': word}}]})}\n\n".encode()

        async def aclose(self):
            closed.append(True)

    def handler(request):
        return httpx.Response(200, stream=Body(), headers={"content-type": "text/event-stream"})

    stream = openai_provider("groq", handler).stream(CHAT, max_tokens=50)
    first = await stream.__anext__()
    await stream.aclose()  # e.g. the candidate hung up
    assert first.text == "One"
    assert closed == [True]


async def test_custom_endpoint_into_a_private_network_is_refused_before_any_request():
    calls = []

    def handler(request):
        calls.append(request)
        return httpx.Response(200, json={"data": []})

    provider = openai_provider("openai_compatible", handler, base_url="https://127.0.0.1/v1")
    with pytest.raises(ValidationError, match="public address"):
        await provider.list_models()
    assert calls == []


async def test_a_server_without_a_model_list_is_reported_as_such():
    with pytest.raises(ProviderListingUnavailable):
        await openai_provider("groq", lambda r: httpx.Response(404, text="Not Found")).list_models()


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


def anthropic_error(status, error_type, message="no"):
    return httpx2.Response(status, json={"type": "error", "error": {"type": error_type, "message": message}})


async def test_anthropic_key_check_lists_models_with_their_context_size():
    seen = []

    def handler(request):
        seen.append(request)
        return httpx2.Response(200, json={
            "data": [{"id": "claude-opus-5-5", "type": "model", "display_name": "Claude Opus 5.5",
                      "created_at": "2026-01-01T00:00:00Z", "max_input_tokens": 1000000}],
            "has_more": False, "first_id": "claude-opus-5-5", "last_id": "claude-opus-5-5"})

    models = await anthropic_provider(handler).list_models()
    assert models == [ModelOption("claude-opus-5-5", "Claude Opus 5.5", 1000000)]
    assert str(seen[0].url).startswith("https://api.anthropic.com/v1/models")
    assert ANTHROPIC_KEY in seen[0].headers.get("authorization", "") + seen[0].headers.get("x-api-key", "")


async def test_anthropic_rejected_key_is_reported_without_the_key():
    def handler(request):
        return anthropic_error(401, "authentication_error", f"invalid x-api-key {ANTHROPIC_KEY}")

    with pytest.raises(ProviderAuthError) as caught:
        await anthropic_provider(handler).list_models()
    assert ANTHROPIC_KEY not in str(caught.value)


@pytest.mark.parametrize(
    "response, error",
    [
        (anthropic_error(404, "not_found_error"), ProviderModelError),
        (anthropic_error(429, "rate_limit_error"), ProviderRateLimited),
        (anthropic_error(529, "overloaded_error"), ProviderUnavailable),
        (anthropic_error(403, "permission_error"), ProviderPermissionError),
        (anthropic_error(402, "billing_error", "Payment required"), ProviderQuotaExceeded),
        (anthropic_error(400, "invalid_request_error",
                         "Your credit balance is too low to access the Anthropic API."), ProviderQuotaExceeded),
        (anthropic_error(413, "request_too_large"), ProviderContextTooLarge),
        (anthropic_error(400, "invalid_request_error", "prompt is too long: 250000 tokens > 200000 maximum"),
         ProviderContextTooLarge),
        (anthropic_error(400, "invalid_request_error"), ValidationError),
    ],
)
async def test_anthropic_failures_become_clear_errors(response, error):
    with pytest.raises(error):
        await anthropic_provider(lambda request: response).complete(CHAT, max_tokens=50)


async def test_anthropic_request_moves_system_text_out_and_sends_no_sampling_params():
    bodies = []

    def handler(request):
        bodies.append(json.loads(request.content))
        return message_stream(["Welcome", " to the interview."])

    messages = [ChatMessage("system", "Be brief."), ChatMessage("assistant", "Hello, I'm your interviewer.")]
    result = await anthropic_provider(handler).complete(messages, max_tokens=200)

    assert result == ChatResult("Welcome to the interview.", "stop", Usage(10, 5))
    body = bodies[0]
    assert body["system"] == "Be brief."
    assert body["model"] == "claude-opus-5-5" and body["max_tokens"] == 200
    # The conversation must open with the user, so a neutral turn goes first.
    assert body["messages"][0]["role"] == "user"
    assert body["messages"][1] == {"role": "assistant", "content": "Hello, I'm your interviewer."}
    assert not {"temperature", "top_p", "top_k"} & body.keys()


async def test_anthropic_streams_the_reply_then_how_it_ended():
    events = [e async for e in anthropic_provider(lambda r: message_stream(["Tell", " me", " more."]))
              .stream(CHAT, max_tokens=50)]
    assert "".join(e.text for e in events) == "Tell me more."
    assert events[-1].finish_reason == "stop" and events[-1].usage == Usage(10, 5)


async def test_anthropic_reply_cut_off_by_the_token_limit_is_marked():
    result = await anthropic_provider(lambda r: message_stream(["Partial"], stop_reason="max_tokens")) \
        .complete(CHAT, max_tokens=5)
    assert result.truncated


async def test_anthropic_refusal_is_raised_not_returned_as_an_answer():
    def handler(request):
        return message_stream([], stop_reason="refusal",
                              stop_details={"type": "refusal", "category": "cyber", "explanation": None})

    with pytest.raises(ProviderRefusal):
        await anthropic_provider(handler).complete(CHAT, max_tokens=50)


# --- JSON replies and output limits ---------------------------------------------


@pytest.mark.parametrize("provider_id, json_mode", [("openai", True), ("groq", True), ("openrouter", False)])
async def test_json_mode_is_requested_only_where_the_provider_supports_it(provider_id, json_mode):
    bodies = []

    def handler(request):
        bodies.append(json.loads(request.content))
        return reply('{"ok": true}')

    await openai_provider(provider_id, handler).complete(CHAT, max_tokens=100, json_output=True)
    await openai_provider(provider_id, handler).complete(CHAT, max_tokens=100)
    assert ("response_format" in bodies[0]) is json_mode
    if json_mode:
        assert bodies[0]["response_format"] == {"type": "json_object"}
    assert "response_format" not in bodies[1]


@pytest.mark.parametrize("message", [
    "max_tokens is too large: 20000. This model supports at most 8192 completion tokens",
    "Invalid 'max_completion_tokens': integer above maximum value",
])
async def test_asking_for_a_longer_reply_than_the_model_allows_is_its_own_error(message):
    def handler(request):
        return httpx.Response(400, json={"error": {"message": message}})

    with pytest.raises(ProviderOutputLimit):
        await openai_provider("openai", handler).complete(CHAT, max_tokens=20000)


async def test_anthropic_output_limit_is_its_own_error():
    response = anthropic_error(
        400, "invalid_request_error",
        "max_tokens: 200000 > 128000, which is the maximum allowed number of output tokens")
    with pytest.raises(ProviderOutputLimit):
        await anthropic_provider(lambda request: response).complete(CHAT, max_tokens=200000)


async def test_anthropic_accepts_the_json_hint_and_answers_normally():
    result = await anthropic_provider(lambda r: message_stream(['{"a": 1}'])).complete(
        CHAT, max_tokens=100, json_output=True)
    assert result.text == '{"a": 1}'
