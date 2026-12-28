"""Practice interview endpoints, against real Postgres.

Skipped unless TEST_DATABASE_URL and TEST_MIGRATION_DATABASE_URL are set
(see test_multi_tenancy.py). The user's provider is a scripted fake, so no
real key is needed and nothing leaves the machine.
"""

from datetime import timedelta

import pytest
from sqlalchemy import update

from app.core.tenancy import set_tenant_context
from app.models import PracticeInterviewTurn, User
from app.modules.ai_providers.base import ProviderQuotaExceeded
from app.modules.practice_interviews import conductor
from app.modules.practice_interviews.service import feedback_limiter, start_limiter
from tests.test_multi_tenancy import (  # noqa: F401  (fixtures are used by name)
    APP_URL,
    OWNER_URL,
    _auth,
    _email,
    client,
    migrated_database,
    sessionmaker,
)
from tests.test_practice_plans import BRIEF, plan_reply
from tests.test_practice_plans_api import _add_key, _create, encryption_key, world  # noqa: F401

pytestmark = pytest.mark.skipif(
    not (APP_URL and OWNER_URL),
    reason="Set TEST_DATABASE_URL and TEST_MIGRATION_DATABASE_URL to run the Postgres tests",
)

PATH = "/api/me/practice-interviews"
ANSWER_1 = "I ran EXPLAIN ANALYZE and found a sequential scan on orders, so I added a partial index."


@pytest.fixture(autouse=True)
def reset_limiters():
    start_limiter.reset()
    feedback_limiter.reset()
    yield
    start_limiter.reset()
    feedback_limiter.reset()


async def _plan(client, world, email):
    await _add_key(client, email)
    world.replies = [BRIEF, plan_reply()]
    response = await _create(client, email)
    assert response.status_code == 201, response.text
    world.calls.clear()
    return response.json()


async def _start(client, world, email):
    plan = await _plan(client, world, email)
    response = await client.post(PATH, json={"plan_id": plan["id"]}, headers=_auth(email))
    assert response.status_code == 201, response.text
    return plan, response.json()


async def _answer(client, email, interview_id, text):
    return await client.post(f"{PATH}/{interview_id}/answers", json={"text": text}, headers=_auth(email))


async def test_a_plan_runs_question_by_question_and_ends_with_checked_feedback(client, world):
    email = _email("dev")
    plan, interview = await _start(client, world, email)
    questions = plan["questions"]

    assert interview["status"] == "in_progress"
    assert interview["question_count"] == 3
    first = interview["turns"][0]
    assert first["kind"] == "main" and first["ai_text"].endswith(questions[0]["text"])
    assert world.calls == []  # the opening costs nothing

    world.replies = [
        {"action": "follow_up", "acknowledgement": "Thanks.", "follow_up": "What did the plan show after the index?"},
        {"action": "next", "acknowledgement": "Clear, thank you."},
        {"action": "next", "acknowledgement": "Got it."},
        {"action": "next", "acknowledgement": "Thanks for that."},
    ]
    after = (await _answer(client, email, interview["id"], ANSWER_1)).json()
    assert after["turns"][-1]["kind"] == "follow_up"
    assert after["turns"][-1]["ai_text"] == "Thanks. What did the plan show after the index?"

    after = (await _answer(client, email, interview["id"], "An index scan, 40x faster.")).json()
    assert after["turns"][-1]["kind"] == "main"
    assert after["turns"][-1]["ai_text"] == f"Clear, thank you. {questions[1]['text']}"  # word for word
    assert after["question_index"] == 1

    await _answer(client, email, interview["id"], "We skipped an index on a write-heavy table.")
    done = (await _answer(client, email, interview["id"], "I fixed our flaky deploys on my own.")).json()
    assert done["status"] == "finished" and done["ended_reason"] == "completed"
    assert done["turns"][-1]["kind"] == "closing"
    assert [t["answer"] is not None for t in done["turns"]] == [True, True, True, True, False]
    assert all(call == ("chat-model", True) for call in world.calls)  # the conversation model

    late = await _answer(client, email, interview["id"], "One more thing")
    assert late.status_code == 409

    world.calls.clear()
    world.replies = [{
        "summary": "Specific and calm.",
        "skills": [
            {"id": "c1", "quotes": ["found a sequential scan on orders"], "level": 3,
             "went_well": "Concrete.", "to_improve": "Give numbers earlier."},
            {"id": "c2", "quotes": ["I single-handedly saved the company"], "level": 4},
        ],
        "strengths": ["Specific examples"], "next_steps": ["Lead with the result"],
    }]
    scored = (await client.post(f"{PATH}/{interview['id']}/feedback", headers=_auth(email))).json()
    assert scored["status"] == "scored"
    assert world.calls == [("smart-model", True)]  # the analysis model
    skills = {s["id"]: s for s in scored["feedback"]["skills"]}
    assert skills["c1"]["level"] == 3
    assert skills["c2"]["level"] is None and skills["c2"]["quotes"] == []  # invented quote dropped
    assert scored["overall_score"] == 3.0

    again = (await client.post(f"{PATH}/{interview['id']}/feedback", headers=_auth(email))).json()
    assert again["feedback"] == scored["feedback"] and len(world.calls) == 1  # written once

    listed = (await client.get(PATH, params={"plan_id": plan["id"]}, headers=_auth(email))).json()
    assert [(i["id"], i["status"]) for i in listed] == [(interview["id"], "scored")]


async def test_a_provider_error_keeps_the_question_open_to_answer_again(client, world):
    email = _email("dev")
    _, interview = await _start(client, world, email)

    world.replies = [ProviderQuotaExceeded("Your Groq key is out of credit")]
    failed = await _answer(client, email, interview["id"], ANSWER_1)
    assert failed.status_code == 402

    fetched = (await client.get(f"{PATH}/{interview['id']}", headers=_auth(email))).json()
    assert len(fetched["turns"]) == 1 and fetched["turns"][0]["answer"] is None

    world.replies = [{"action": "next", "acknowledgement": "Thanks."}]
    retried = await _answer(client, email, interview["id"], ANSWER_1)
    assert retried.status_code == 200 and retried.json()["question_index"] == 1


async def test_ending_early_then_feedback_without_answers_costs_nothing(client, world):
    email = _email("dev")
    _, interview = await _start(client, world, email)

    ended = (await client.post(f"{PATH}/{interview['id']}/end", headers=_auth(email))).json()
    assert (ended["status"], ended["ended_reason"]) == ("finished", "ended_early")

    scored = (await client.post(f"{PATH}/{interview['id']}/feedback", headers=_auth(email))).json()
    assert scored["status"] == "scored" and scored["overall_score"] is None
    assert all(s["level"] is None for s in scored["feedback"]["skills"])
    assert world.calls == []


async def test_running_out_of_time_wraps_up_without_asking_the_model(client, world, sessionmaker, monkeypatch):
    email = _email("dev")
    _, interview = await _start(client, world, email)
    monkeypatch.setattr(conductor, "MAX_TURN_SECONDS", 24 * 3600)

    async with sessionmaker() as session:
        user = (await session.execute(User.__table__.select().where(User.email == email))).first()
        await set_tenant_context(session, user_id=user.id)
        started = conductor.now() - timedelta(hours=2)
        await session.execute(
            update(PracticeInterviewTurn)
            .where(PracticeInterviewTurn.interview_id == interview["id"])
            .values(asked_at=started)
        )
        await session.commit()

    done = (await _answer(client, email, interview["id"], ANSWER_1)).json()
    assert (done["status"], done["ended_reason"]) == ("finished", "time_up")
    assert done["turns"][-1]["ai_text"] == conductor.TIME_UP_CLOSING
    assert world.calls == []


async def test_interviews_are_private_to_their_owner(client, world):
    alice, bob = _email("alice"), _email("bob")
    plan, interview = await _start(client, world, alice)
    await _add_key(client, bob)

    assert (await client.get(f"{PATH}/{interview['id']}", headers=_auth(bob))).status_code == 404
    assert (await _answer(client, bob, interview["id"], "hijack")).status_code == 404
    assert (await client.get(PATH, headers=_auth(bob))).json() == []
    # Bob cannot start an interview from Alice's plan either.
    stolen = await client.post(PATH, json={"plan_id": plan["id"]}, headers=_auth(bob))
    assert stolen.status_code == 404


async def test_starting_needs_a_saved_key(client, world):
    email = _email("dev")
    plan = await _plan(client, world, email)
    keys = (await client.get("/api/me/ai-credentials", headers=_auth(email))).json()
    await client.delete(f"/api/me/ai-credentials/{keys[0]['id']}", headers=_auth(email))

    response = await client.post(PATH, json={"plan_id": plan["id"]}, headers=_auth(email))
    assert response.status_code == 404
    assert "Add an AI provider key" in response.text


async def test_recent_interviews_are_bounded_and_scoped_to_the_owner(client, world):
    email = _email("recent")
    plan, first = await _start(client, world, email)
    headers = _auth(email)
    second = await client.post(PATH, json={"plan_id": plan["id"]}, headers=headers)
    assert second.status_code == 201
    await _start(client, world, _email("another"))
    recent = (await client.get(PATH, params={"limit": 1}, headers=headers)).json()
    assert [row["id"] for row in recent] == [second.json()["id"]]
    assert not {"turns", "questions", "feedback", "competencies"}.intersection(recent[0])
    history = (await client.get(PATH, headers=headers)).json()
    assert [row["id"] for row in history] == [second.json()["id"], first["id"]]
    for value in (0, 101):
        assert (await client.get(PATH, params={"limit": value}, headers=headers)).status_code == 422
