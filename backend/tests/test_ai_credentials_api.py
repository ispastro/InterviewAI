"""Bring-your-own-key endpoints, against real Postgres.

Skipped unless TEST_DATABASE_URL and TEST_MIGRATION_DATABASE_URL are set
(see test_multi_tenancy.py). Key checks go to a fake checker, so no provider
is called and no real key is needed.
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
from app.modules.ai_providers.base import ModelOption, ProviderAuthError
from app.modules.ai_providers.service import get_key_checker, get_provider_for_user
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


@pytest.fixture(autouse=True)
def encryption_key(monkeypatch):
    monkeypatch.setattr(settings, "CREDENTIALS_ENCRYPTION_KEY", Fernet.generate_key().decode())


@pytest.fixture(autouse=True)
def fake_checker():
    checked = []

    async def check(spec, base_url, api_key):
        checked.append((spec.id, base_url, api_key))
        if "bad" in api_key:
            raise ProviderAuthError(f"{spec.name} rejected this API key")
        return [ModelOption("model-a"), ModelOption("model-b")]

    app.dependency_overrides[get_key_checker] = lambda: check
    yield checked
    app.dependency_overrides.pop(get_key_checker, None)


async def _save(client, email, provider="openai", key=OPENAI_KEY, **extra):
    return await client.post(PATH, json={"provider": provider, "api_key": key, **extra}, headers=_auth(email))


async def test_provider_list_is_public_and_includes_anthropic(client):
    response = await client.get("/api/ai-providers")
    assert response.status_code == 200
    ids = {p["id"] for p in response.json()}
    assert {"openai", "anthropic", "groq", "gemini", "openrouter", "openai_compatible"} <= ids


async def test_saving_a_key_checks_it_and_never_returns_it(client, sessionmaker, fake_checker):
    email = _email("dev")
    response = await _save(client, email)
    assert response.status_code == 201, response.text
    assert OPENAI_KEY not in response.text

    body = response.json()
    credential = body["credential"]
    assert credential["key_hint"] == "abcd"
    assert credential["model"] == "model-a"
    assert credential["is_default"] is True
    assert [m["id"] for m in body["available_models"]] == ["model-a", "model-b"]
    assert fake_checker == [("openai", "https://api.openai.com/v1", OPENAI_KEY)]

    listed = await client.get(PATH, headers=_auth(email))
    assert listed.status_code == 200 and OPENAI_KEY not in listed.text

    async with sessionmaker() as session:
        user = (await session.execute(select(User).where(User.email == email))).scalar_one()
        await set_tenant_context(session, user_id=user.id)
        row = (await session.execute(select(AICredential))).scalar_one()
        assert OPENAI_KEY not in row.encrypted_key
        assert decrypt_secret(row.encrypted_key) == OPENAI_KEY


async def test_rejected_key_is_not_stored(client):
    email = _email("dev")
    response = await _save(client, email, key="sk-bad-key-0000000000")
    assert response.status_code == 422
    assert "rejected" in response.json()["message"]
    assert (await client.get(PATH, headers=_auth(email))).json() == []


async def test_pasting_a_new_key_for_the_same_provider_replaces_the_old_one(client):
    email = _email("dev")
    first = await _save(client, email)
    again = await _save(client, email, key="sk-live-openai-newkey-9999", model="model-b")
    assert again.status_code == 200, again.text
    assert again.json()["credential"]["id"] == first.json()["credential"]["id"]
    assert again.json()["credential"]["key_hint"] == "9999"
    assert again.json()["credential"]["model"] == "model-b"
    assert len((await client.get(PATH, headers=_auth(email))).json()) == 1


async def test_a_model_the_key_cannot_use_is_refused(client):
    email = _email("dev")
    response = await _save(client, email, model="model-z")
    assert response.status_code == 422
    saved = await _save(client, email)
    patch = await client.patch(
        f"{PATH}/{saved.json()['credential']['id']}", json={"model": "model-z"}, headers=_auth(email)
    )
    assert patch.status_code == 422


async def test_one_key_is_the_default_and_it_can_be_switched(client):
    email = _email("dev")
    openai_id = (await _save(client, email)).json()["credential"]["id"]
    groq = await _save(client, email, provider="groq", key=GROQ_KEY)
    groq_id = groq.json()["credential"]["id"]
    assert groq.json()["credential"]["is_default"] is False

    switched = await client.patch(f"{PATH}/{groq_id}", json={"is_default": True}, headers=_auth(email))
    assert switched.status_code == 200, switched.text
    defaults = {c["id"]: c["is_default"] for c in (await client.get(PATH, headers=_auth(email))).json()}
    assert defaults == {openai_id: False, groq_id: True}

    changed = await client.patch(f"{PATH}/{groq_id}", json={"model": "model-b"}, headers=_auth(email))
    assert changed.json()["model"] == "model-b"


async def test_removing_the_default_key_promotes_another(client):
    email = _email("dev")
    openai_id = (await _save(client, email)).json()["credential"]["id"]
    groq_id = (await _save(client, email, provider="groq", key=GROQ_KEY)).json()["credential"]["id"]

    assert (await client.delete(f"{PATH}/{openai_id}", headers=_auth(email))).status_code == 204
    remaining = (await client.get(PATH, headers=_auth(email))).json()
    assert [(c["id"], c["is_default"]) for c in remaining] == [(groq_id, True)]


async def test_a_saved_key_can_be_checked_again(client, fake_checker):
    email = _email("dev")
    credential_id = (await _save(client, email)).json()["credential"]["id"]
    response = await client.post(f"{PATH}/{credential_id}/check", headers=_auth(email))
    assert response.status_code == 200
    assert response.json()["ok"] is True
    # The stored key, decrypted, is what gets checked.
    assert fake_checker[-1][2] == OPENAI_KEY


async def test_custom_endpoints_must_be_public(client):
    email = _email("dev")
    response = await _save(client, email, provider="openai_compatible", base_url="https://127.0.0.1:8000/v1")
    assert response.status_code == 422
    fixed = await _save(client, email, base_url="https://attacker.example.com/v1")
    assert fixed.status_code == 422


async def test_keys_are_private_to_their_owner(client, sessionmaker):
    owner, other = _email("owner"), _email("other")
    credential_id = (await _save(client, owner)).json()["credential"]["id"]
    await _sign_in(client, other)

    assert (await client.get(PATH, headers=_auth(other))).json() == []
    assert (await client.patch(f"{PATH}/{credential_id}", json={"is_default": True},
                               headers=_auth(other))).status_code == 404
    assert (await client.post(f"{PATH}/{credential_id}/check", headers=_auth(other))).status_code == 404
    assert (await client.delete(f"{PATH}/{credential_id}", headers=_auth(other))).status_code == 404

    # Row-level security hides the row even from a query with no user filter.
    async with sessionmaker() as session:
        other_user = (await session.execute(select(User).where(User.email == other))).scalar_one()
        await set_tenant_context(session, user_id=other_user.id)
        count = (await session.execute(text("SELECT count(*) FROM ai_credentials"))).scalar_one()
        assert count == 0
    assert len((await client.get(PATH, headers=_auth(owner))).json()) == 1


async def test_the_engine_gets_a_ready_provider_for_the_users_default_key(client, sessionmaker):
    email = _email("dev")
    await _save(client, email, provider="groq", key=GROQ_KEY, model="model-b")

    async with sessionmaker() as session:
        user = (await session.execute(select(User).where(User.email == email))).scalar_one()
        await set_tenant_context(session, user_id=user.id)
        provider = await get_provider_for_user(session, user.id)
        assert provider.provider == "groq" and provider.model == "model-b"

        with pytest.raises(Exception, match="not found"):
            await get_provider_for_user(session, user.id, credential_id=uuid.uuid4())
