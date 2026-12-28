"""Bring-your-own-key endpoints, against real Postgres.

Skipped unless TEST_DATABASE_URL and TEST_MIGRATION_DATABASE_URL are set
(see test_multi_tenancy.py). Providers are replaced by a fake whose behaviour
each test sets, so no real key is needed and nothing leaves the machine.
"""

import uuid

import pytest
from cryptography.fernet import Fernet
from sqlalchemy import select, text

from app.config import settings
from app.core.crypto import decrypt_secret
from app.core.tenancy import set_tenant_context
from app.main import app
from app.models import AICredential, User
from app.modules.ai_providers.base import (
    ChatResult,
    ModelOption,
    ProviderAuthError,
    ProviderModelError,
    ProviderPermissionError,
    ProviderQuotaExceeded,
    ProviderRateLimited,
)
from app.modules.ai_providers.service import get_provider_factory, get_provider_for_user, key_check_limiter
from tests.test_multi_tenancy import (  # noqa: F401  (fixtures are used by name)
    APP_URL,
    OWNER_URL,
    _auth,
    _email,
    _sign_in,
    client,
    migrated_database,
    sessionmaker,
)

pytestmark = pytest.mark.skipif(
    not (APP_URL and OWNER_URL),
    reason="Set TEST_DATABASE_URL and TEST_MIGRATION_DATABASE_URL to run the Postgres tests",
)

PATH = "/api/me/ai-credentials"
OPENAI_KEY = "sk-live-openai-0123456789abcd"
GROQ_KEY = "gsk_live_groq_0123456789wxyz"


class World:
    """What the fake providers do. Tests change it to simulate each situation."""

    def __init__(self):
        self.models = [ModelOption("model-a"), ModelOption("model-b")]
        self.list_error = None
        self.chat_error = None
        self.bad_models = {"dead-model"}
        self.calls = []


class FakeProvider:
    def __init__(self, world, spec, api_key, base_url, model):
        self.world, self.provider, self.model = world, spec.id, model
        self.api_key, self.base_url = api_key, base_url

    async def list_models(self):
        self.world.calls.append(("list", self.api_key))
        if "bad" in self.api_key:
            raise ProviderAuthError("rejected this API key")
        if self.world.list_error:
            raise self.world.list_error
        return self.world.models

    async def complete(self, messages, *, max_tokens, json_output=False):
        self.world.calls.append(("probe", self.api_key, self.model, max_tokens))
        if "bad" in self.api_key:
            raise ProviderAuthError("rejected this API key")
        if self.world.chat_error:
            raise self.world.chat_error
        if self.model in self.world.bad_models:
            raise ProviderModelError(f"does not offer the model '{self.model}'")
        return ChatResult("ready", "stop")


@pytest.fixture(autouse=True)
def encryption_key(monkeypatch):
    monkeypatch.setattr(settings, "CREDENTIALS_ENCRYPTION_KEY", Fernet.generate_key().decode())


@pytest.fixture(autouse=True)
def world():
    state = World()
    app.dependency_overrides[get_provider_factory] = lambda: (
        lambda spec, api_key, base_url, model: FakeProvider(state, spec, api_key, base_url, model)
    )
    key_check_limiter.reset()
    yield state
    app.dependency_overrides.pop(get_provider_factory, None)
    key_check_limiter.reset()


async def _save(client, email, provider="openai", key=OPENAI_KEY, model="model-a", **extra):
    body = {"provider": provider, "api_key": key, **extra}
    if model:
        body["model"] = model
    return await client.post(PATH, json=body, headers=_auth(email))


async def _list(client, email):
    return (await client.get(PATH, headers=_auth(email))).json()


# --- Choosing a provider and model --------------------------------------------


async def test_provider_list_is_public_and_includes_anthropic(client):
    response = await client.get("/api/ai-providers")
    assert response.status_code == 200
    ids = {p["id"] for p in response.json()}
    assert {"openai", "anthropic", "groq", "gemini", "openrouter", "openai_compatible"} <= ids


async def test_pasting_a_key_lists_its_models_without_saving_anything(client, world):
    email = _email("dev")
    response = await client.post("/api/ai-providers/openai/models", json={"api_key": OPENAI_KEY},
                                 headers=_auth(email))
    assert response.status_code == 200, response.text
    assert response.json() == {
        "models": [{"id": "model-a", "name": None, "context_window": None},
                   {"id": "model-b", "name": None, "context_window": None}],
        "listing_available": True,
        "suggested_model": None,
    }
    assert world.calls == [("list", OPENAI_KEY)]
    assert await _list(client, email) == []


async def test_a_key_that_cannot_list_models_asks_the_user_to_name_one(client, world):
    world.list_error = ProviderPermissionError("missing scope api.model.read")
    response = await client.post("/api/ai-providers/openai/models", json={"api_key": OPENAI_KEY},
                                 headers=_auth(_email("dev")))
    assert response.json()["listing_available"] is False


async def test_the_model_is_never_guessed(client):
    response = await _save(client, _email("dev"), model=None)
    assert response.status_code == 422
    assert response.json()["message"] == "Choose a model"


# --- Saving a key -------------------------------------------------------------


async def test_saving_proves_the_key_and_model_work_then_stores_the_key_encrypted(client, sessionmaker, world):
    email = _email("dev")
    response = await _save(client, email)
    assert response.status_code == 201, response.text
    assert OPENAI_KEY not in response.text

    credential = response.json()["credential"]
    assert credential["key_hint"] == "abcd"
    assert credential["model"] == "model-a" and credential["analysis_model"] is None
    assert credential["status"] == "active" and credential["is_default"] is True
    # A free model listing, then one tiny probe of the chosen model.
    assert world.calls == [("list", OPENAI_KEY), ("probe", OPENAI_KEY, "model-a", 32)]
    assert OPENAI_KEY not in (await client.get(PATH, headers=_auth(email))).text

    async with sessionmaker() as session:
        user = (await session.execute(select(User).where(User.email == email))).scalar_one()
        await set_tenant_context(session, user_id=user.id)
        row = (await session.execute(select(AICredential))).scalar_one()
        assert OPENAI_KEY not in row.encrypted_key
        assert decrypt_secret(row.encrypted_key) == OPENAI_KEY


async def test_a_separate_analysis_model_is_probed_too(client, world):
    response = await _save(client, _email("dev"), analysis_model="model-b")
    assert response.status_code == 201, response.text
    assert response.json()["credential"]["analysis_model"] == "model-b"
    assert sorted(c[2] for c in world.calls if c[0] == "probe") == ["model-a", "model-b"]


async def test_a_pasted_key_is_tidied_before_it_is_used(client, world):
    email = _email("dev")
    response = await _save(client, email, key=f'OPENAI_API_KEY="{OPENAI_KEY}"\n')
    assert response.status_code == 201, response.text
    assert world.calls[0] == ("list", OPENAI_KEY)


async def test_a_key_for_another_provider_is_caught_without_calling_anyone(client, world):
    response = await _save(client, _email("dev"), key="sk-ant-api03-0123456789abcdef")
    assert response.status_code == 422
    assert "Anthropic" in response.json()["message"]
    assert world.calls == []


@pytest.mark.parametrize(
    "key, chat_error, status",
    [
        ("sk-bad-key-0000000000", None, 422),  # rejected
        (OPENAI_KEY, ProviderQuotaExceeded("Your OpenAI account is out of credit"), 402),  # lists, cannot chat
        (OPENAI_KEY, ProviderRateLimited("slow down"), 429),
    ],
)
async def test_a_key_that_cannot_run_an_interview_is_not_stored(client, world, key, chat_error, status):
    world.chat_error = chat_error
    email = _email("dev")
    response = await _save(client, email, key=key)
    assert response.status_code == status, response.text
    assert await _list(client, email) == []


async def test_a_chat_only_key_is_accepted_when_its_model_answers(client, world):
    world.list_error = ProviderPermissionError("missing scope api.model.read")
    response = await _save(client, _email("dev"), model="any-model-name")
    assert response.status_code == 201, response.text
    assert response.json()["available_models"] == []


async def test_pasting_a_new_key_for_the_same_provider_replaces_the_old_one(client):
    email = _email("dev")
    first = await _save(client, email)
    again = await _save(client, email, key="sk-live-openai-newkey-9999", model="model-b")
    assert again.status_code == 200, again.text
    assert again.json()["credential"]["id"] == first.json()["credential"]["id"]
    assert again.json()["credential"]["key_hint"] == "9999"
    assert again.json()["credential"]["model"] == "model-b"
    assert len(await _list(client, email)) == 1


async def test_a_model_the_key_cannot_use_is_refused(client):
    email = _email("dev")
    assert (await _save(client, email, model="model-z")).status_code == 422
    saved = await _save(client, email)
    credential_id = saved.json()["credential"]["id"]
    patch = await client.patch(f"{PATH}/{credential_id}", json={"model": "dead-model"}, headers=_auth(email))
    assert patch.status_code == 422
    assert (await _list(client, email))[0]["model"] == "model-a"


async def test_custom_endpoints_must_be_public(client, monkeypatch):
    # Developers may explicitly allow a local model server in their .env.
    monkeypatch.setattr(settings, "ALLOW_PRIVATE_AI_ENDPOINTS", False)
    email = _email("dev")
    response = await _save(client, email, provider="openai_compatible", base_url="https://127.0.0.1:8000/v1")
    assert response.status_code == 422
    fixed = await _save(client, email, base_url="https://attacker.example.com/v1")
    assert fixed.status_code == 422


# --- Managing keys ------------------------------------------------------------


async def test_one_key_is_the_default_and_it_can_be_switched(client):
    email = _email("dev")
    openai_id = (await _save(client, email)).json()["credential"]["id"]
    groq = await _save(client, email, provider="groq", key=GROQ_KEY)
    groq_id = groq.json()["credential"]["id"]
    assert groq.json()["credential"]["is_default"] is False

    switched = await client.patch(f"{PATH}/{groq_id}", json={"is_default": True}, headers=_auth(email))
    assert switched.status_code == 200, switched.text
    assert {c["id"]: c["is_default"] for c in await _list(client, email)} == {openai_id: False, groq_id: True}

    changed = await client.patch(f"{PATH}/{groq_id}", json={"analysis_model": "model-b"}, headers=_auth(email))
    assert changed.json()["analysis_model"] == "model-b"
    cleared = await client.patch(f"{PATH}/{groq_id}", json={"analysis_model": None}, headers=_auth(email))
    assert cleared.json()["analysis_model"] is None


async def test_removing_the_default_key_promotes_another(client):
    email = _email("dev")
    openai_id = (await _save(client, email)).json()["credential"]["id"]
    groq_id = (await _save(client, email, provider="groq", key=GROQ_KEY)).json()["credential"]["id"]

    assert (await client.delete(f"{PATH}/{openai_id}", headers=_auth(email))).status_code == 204
    assert [(c["id"], c["is_default"]) for c in await _list(client, email)] == [(groq_id, True)]


async def test_a_check_records_why_a_key_stopped_working_and_when_it_recovers(client, world):
    email = _email("dev")
    credential_id = (await _save(client, email)).json()["credential"]["id"]
    check = f"{PATH}/{credential_id}/check"

    world.chat_error = ProviderQuotaExceeded("Your OpenAI account is out of credit")
    failed = await client.post(check, headers=_auth(email))
    assert failed.status_code == 200
    assert failed.json() == {"ok": False, "status": "no_credit",
                             "message": "Your OpenAI account is out of credit", "available_models": []}
    saved = (await _list(client, email))[0]
    assert saved["status"] == "no_credit" and "out of credit" in saved["last_error"]

    # Passing trouble is reported but does not mark the key as broken.
    world.chat_error = ProviderRateLimited("slow down")
    assert (await client.post(check, headers=_auth(email))).json()["status"] == "no_credit"

    world.chat_error = None
    recovered = await client.post(check, headers=_auth(email))
    assert recovered.json()["ok"] is True and recovered.json()["status"] == "active"
    assert (await _list(client, email))[0]["last_error"] is None


async def test_a_key_that_can_no_longer_be_decrypted_asks_to_be_added_again(client, monkeypatch):
    email = _email("dev")
    credential_id = (await _save(client, email)).json()["credential"]["id"]
    monkeypatch.setattr(settings, "CREDENTIALS_ENCRYPTION_KEY", Fernet.generate_key().decode())
    response = await client.post(f"{PATH}/{credential_id}/check", headers=_auth(email))
    assert response.json()["ok"] is False and response.json()["status"] == "needs_reentry"


async def test_key_checks_are_rate_limited(client):
    email = _email("dev")
    for _ in range(20):
        ok = await client.post("/api/ai-providers/openai/models", json={"api_key": OPENAI_KEY},
                               headers=_auth(email))
        assert ok.status_code == 200
    limited = await client.post("/api/ai-providers/openai/models", json={"api_key": OPENAI_KEY},
                                headers=_auth(email))
    assert limited.status_code == 429
    # Another user is unaffected.
    other = await client.post("/api/ai-providers/openai/models", json={"api_key": OPENAI_KEY},
                              headers=_auth(_email("other")))
    assert other.status_code == 200


# --- Privacy and use ----------------------------------------------------------


async def test_keys_are_private_to_their_owner(client, sessionmaker):
    owner, other = _email("owner"), _email("other")
    credential_id = (await _save(client, owner)).json()["credential"]["id"]
    await _sign_in(client, other)

    assert await _list(client, other) == []
    assert (await client.patch(f"{PATH}/{credential_id}", json={"is_default": True},
                               headers=_auth(other))).status_code == 404
    assert (await client.post(f"{PATH}/{credential_id}/check", headers=_auth(other))).status_code == 404
    assert (await client.delete(f"{PATH}/{credential_id}", headers=_auth(other))).status_code == 404

    # Row-level security hides the row even from a query with no user filter.
    async with sessionmaker() as session:
        other_user = (await session.execute(select(User).where(User.email == other))).scalar_one()
        await set_tenant_context(session, user_id=other_user.id)
        assert (await session.execute(text("SELECT count(*) FROM ai_credentials"))).scalar_one() == 0
    assert len(await _list(client, owner)) == 1


async def test_the_engine_gets_a_provider_per_role_for_the_default_key(client, sessionmaker):
    email = _email("dev")
    await _save(client, email, provider="groq", key=GROQ_KEY, model="model-a", analysis_model="model-b")

    async with sessionmaker() as session:
        user = (await session.execute(select(User).where(User.email == email))).scalar_one()
        await set_tenant_context(session, user_id=user.id)
        conversation = await get_provider_for_user(session, user.id)
        analysis = await get_provider_for_user(session, user.id, role="analysis")
        assert (conversation.provider, conversation.model) == ("groq", "model-a")
        assert analysis.model == "model-b"

        with pytest.raises(Exception, match="not found"):
            await get_provider_for_user(session, user.id, credential_id=uuid.uuid4())
