"""Practice plan endpoints, against real Postgres.

Skipped unless TEST_DATABASE_URL and TEST_MIGRATION_DATABASE_URL are set
(see test_multi_tenancy.py). The user's provider is a scripted fake, so no
real key is needed and nothing leaves the machine.
"""

import copy
import json

import pytest
from cryptography.fernet import Fernet
from sqlalchemy import select, text

from app.config import settings
from app.core.tenancy import set_tenant_context
from app.main import app
from app.models import User
from app.modules.ai_providers.base import ChatResult, ModelOption, ProviderQuotaExceeded
from app.modules.ai_providers.service import get_provider_factory, key_check_limiter
from app.modules.practice_plans.service import plan_limiter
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
from tests.test_practice_plans import BRIEF, POSTING, plan_reply

pytestmark = pytest.mark.skipif(
    not (APP_URL and OWNER_URL),
    reason="Set TEST_DATABASE_URL and TEST_MIGRATION_DATABASE_URL to run the Postgres tests",
)

PATH = "/api/me/practice-plans"
GROQ_KEY = "gsk_live_groq_0123456789wxyz"


class World:
    def __init__(self):
        self.replies = []       # scripted answers to plan requests, in order
        self.calls = []         # (model, json_output) for each plan request


class FakeProvider:
    def __init__(self, world, spec, api_key, base_url, model):
        self.world, self.provider, self.model = world, spec.id, model

    async def list_models(self):
        return [ModelOption("chat-model"), ModelOption("smart-model")]

    async def complete(self, messages, *, max_tokens, json_output=False):
        if max_tokens <= 32:  # the check when a key is saved
            return ChatResult("ready", "stop")
        self.world.calls.append((self.model, json_output))
        reply = self.world.replies.pop(0)
        if isinstance(reply, Exception):
            raise reply
        return ChatResult(json.dumps(reply), "stop")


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
    plan_limiter.reset()
    yield state
    app.dependency_overrides.pop(get_provider_factory, None)
    key_check_limiter.reset()
    plan_limiter.reset()


async def _add_key(client, email):
    response = await client.post(
        "/api/me/ai-credentials",
        json={"provider": "groq", "api_key": GROQ_KEY, "model": "chat-model", "analysis_model": "smart-model"},
        headers=_auth(email),
    )
    assert response.status_code == 201, response.text
    return response.json()["credential"]["id"]


async def _create(client, email, **extra):
    return await client.post(PATH, json={"job_description": POSTING, **extra}, headers=_auth(email))


async def test_a_pasted_job_description_becomes_a_saved_practice_plan(client, world):
    email = _email("dev")
    await _add_key(client, email)
    world.replies = [BRIEF, plan_reply()]

    response = await _create(client, email, cv_text="Built a ledger at Foo Bank.", duration_minutes=45)

    assert response.status_code == 201, response.text
    plan = response.json()
    assert plan["role_title"] == "Senior Backend Engineer"
    assert plan["company"] == "Acme Payments"
    assert plan["requirements"] == BRIEF["requirements"]
    assert plan["duration_minutes"] == 45
    assert [c["id"] for c in plan["competencies"]] == ["c1", "c2"]
    assert (plan["provider"], plan["model"], plan["version"]) == ("groq", "smart-model", 1)
    assert plan["cv_text"] == "Built a ledger at Foo Bank."
    # Both steps used the analysis model, in JSON mode.
    assert world.calls == [("smart-model", True), ("smart-model", True)]

    listed = (await client.get(PATH, headers=_auth(email))).json()
    assert [(p["id"], p["role_title"]) for p in listed] == [(plan["id"], "Senior Backend Engineer")]
    fetched = await client.get(f"{PATH}/{plan['id']}", headers=_auth(email))
    assert fetched.json()["questions"] == plan["questions"]


async def test_regenerating_keeps_the_documents_and_bumps_the_version(client, world):
    email = _email("dev")
    await _add_key(client, email)
    world.replies = [BRIEF, plan_reply()]
    plan = (await _create(client, email)).json()

    world.replies = [BRIEF, plan_reply(("Designing reliable REST APIs", "ownership"))]
    response = await client.post(f"{PATH}/{plan['id']}/regenerate", json={"duration_minutes": 20},
                                 headers=_auth(email))

    assert response.status_code == 200, response.text
    again = response.json()
    assert (again["id"], again["version"], again["duration_minutes"]) == (plan["id"], 2, 20)
    assert again["competencies"][0]["source_text"] == "Designing reliable REST APIs"
    assert again["job_description"] == POSTING


async def test_without_a_key_the_user_is_told_to_add_one(client, world):
    email = _email("dev")
    await _sign_in(client, email)
    response = await _create(client, email)
    assert response.status_code == 404
    assert "Add an AI provider key" in response.json()["message"]
    assert world.calls == []


async def test_text_that_is_not_a_job_description_is_refused_and_nothing_is_saved(client, world):
    email = _email("dev")
    await _add_key(client, email)
    world.replies = [{"is_job_description": False, "reason": "This is a cover letter."}]

    response = await _create(client, email)

    assert response.status_code == 422
    assert response.json()["message"] == "This does not look like a job description"
    assert (await client.get(PATH, headers=_auth(email))).json() == []


async def test_a_short_paste_is_refused_before_any_model_call(client, world):
    email = _email("dev")
    await _add_key(client, email)
    response = await client.post(PATH, json={"job_description": "Python dev"}, headers=_auth(email))
    assert response.status_code == 422
    assert world.calls == []


async def test_a_key_out_of_credit_is_reported_as_payment_required(client, world):
    email = _email("dev")
    await _add_key(client, email)
    world.replies = [ProviderQuotaExceeded("Your account is out of credit")]
    response = await _create(client, email)
    assert response.status_code == 402


async def test_plan_generation_is_rate_limited(client, world, monkeypatch):
    email = _email("dev")
    await _add_key(client, email)
    monkeypatch.setattr(plan_limiter, "limit", 1)
    world.replies = [BRIEF, plan_reply()]
    assert (await _create(client, email)).status_code == 201
    assert (await _create(client, email)).status_code == 429


async def test_practice_plans_are_private_to_their_owner(client, world, sessionmaker):
    owner, other = _email("owner"), _email("other")
    await _add_key(client, owner)
    world.replies = [copy.deepcopy(BRIEF), plan_reply()]
    plan_id = (await _create(client, owner)).json()["id"]
    await _sign_in(client, other)

    assert (await client.get(PATH, headers=_auth(other))).json() == []
    assert (await client.get(f"{PATH}/{plan_id}", headers=_auth(other))).status_code == 404
    assert (await client.delete(f"{PATH}/{plan_id}", headers=_auth(other))).status_code == 404

    async with sessionmaker() as session:
        other_user = (await session.execute(select(User).where(User.email == other))).scalar_one()
        await set_tenant_context(session, user_id=other_user.id)
        assert (await session.execute(text("SELECT count(*) FROM practice_plans"))).scalar_one() == 0

    assert (await client.delete(f"{PATH}/{plan_id}", headers=_auth(owner))).status_code == 204
    assert (await client.get(PATH, headers=_auth(owner))).json() == []


async def test_uploaded_documents_are_turned_into_text(client):
    email = _email("dev")
    await _sign_in(client, email)
    files = {"file": ("posting.txt", POSTING.encode(), "text/plain")}
    response = await client.post("/api/documents/extract-text", files=files, headers=_auth(email))
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["filename"] == "posting.txt"
    assert "Senior Backend Engineer" in body["text"]
    assert body["characters"] == len(body["text"])
