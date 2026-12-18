"""Company profile and interview plan endpoints, against real Postgres.

Skipped unless TEST_DATABASE_URL and TEST_MIGRATION_DATABASE_URL are set
(see test_multi_tenancy.py). The LLM is replaced by a fake generator.
"""

import pytest
from sqlalchemy import select

from app.main import app
from app.models import AuditLog, InterviewPlan
from app.modules.interview_plans.service import get_plan_generator
from tests.test_interview_plan_rules import FakeGenerator, valid_plan
from tests.test_multi_tenancy import (  # noqa: F401  (fixtures are used by name)
    APP_URL,
    OWNER_URL,
    _auth,
    _create_job,
    _create_org,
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


@pytest.fixture
def fake_llm():
    generator = FakeGenerator(*[valid_plan() for _ in range(5)])
    app.dependency_overrides[get_plan_generator] = lambda: generator
    yield generator
    app.dependency_overrides.pop(get_plan_generator, None)


async def _org_with_job(client):
    owner = _email("owner")
    org_id = await _create_org(client, owner)
    job_id = (await _create_job(client, owner, org_id)).json()["id"]
    return owner, org_id, job_id


async def test_profile_is_empty_until_an_admin_fills_it_in(client):
    owner, org_id, _ = await _org_with_job(client)
    path = f"/api/organizations/{org_id}/profile"

    empty = await client.get(path, headers=_auth(owner))
    assert empty.status_code == 200
    assert empty.json()["values"] == [] and empty.json()["interview_tone"] == "warm"

    body = {"about": "We build hiring tools.", "values": [{"name": "Curiosity", "description": "Ask why"}],
            "interview_guidelines": ["No brain-teasers"], "interview_tone": "neutral"}
    saved = await client.put(path, json=body, headers=_auth(owner))
    assert saved.status_code == 200, saved.text
    assert (await client.get(path, headers=_auth(owner))).json()["values"] == body["values"]


async def test_recruiter_cannot_edit_profile_and_viewer_cannot_generate(client, fake_llm):
    owner, org_id, job_id = await _org_with_job(client)
    recruiter, viewer = _email("recruiter"), _email("viewer")
    for email, role in ((recruiter, "recruiter"), (viewer, "viewer")):
        await _sign_in(client, email)
        added = await client.post(f"/api/organizations/{org_id}/members",
                                  json={"email": email, "role": role}, headers=_auth(owner))
        assert added.status_code == 201, added.text

    profile = await client.put(f"/api/organizations/{org_id}/profile", json={"about": "x"},
                               headers=_auth(recruiter))
    assert profile.status_code == 403
    generate = await client.post(f"/api/organizations/{org_id}/jobs/{job_id}/plan/generate",
                                 headers=_auth(viewer))
    assert generate.status_code == 403
    assert fake_llm.prompts == []


async def test_generate_edit_and_approve_lifecycle(client, fake_llm, sessionmaker):
    owner, org_id, job_id = await _org_with_job(client)
    base = f"/api/organizations/{org_id}/jobs/{job_id}/plan"

    assert (await client.get(base, headers=_auth(owner))).status_code == 404

    draft = await client.post(f"{base}/generate", headers=_auth(owner))
    assert draft.status_code == 200, draft.text
    plan = draft.json()
    assert (plan["status"], plan["version"], plan["generated_by_model"]) == ("draft", 1, "fake-model")
    assert [q["id"] for q in plan["questions"]] == ["q1", "q2", "q3"]

    approved = await client.post(f"{base}/approve", headers=_auth(owner))
    assert approved.status_code == 200
    assert approved.json()["status"] == "approved" and approved.json()["approved_at"]
    assert (await client.post(f"{base}/approve", headers=_auth(owner))).status_code == 409

    # Editing an approved plan sends it back for approval.
    edit = {k: plan[k] for k in ("duration_minutes", "competencies", "questions")}
    edit["questions"][0]["text"] = "Describe the hardest production bug you fixed in Python."
    edited = await client.put(base, json=edit, headers=_auth(owner))
    assert edited.status_code == 200, edited.text
    assert (edited.json()["status"], edited.json()["version"]) == ("draft", 2)
    assert edited.json()["approved_at"] is None

    redraft = await client.post(f"{base}/generate", headers=_auth(owner))
    assert redraft.json()["version"] == 3

    # Every step is in the organization's audit log.
    logs = (await client.get(f"/api/organizations/{org_id}/audit-logs", headers=_auth(owner))).json()
    actions = [entry["action"] for entry in logs]
    for action in ("interview_plan.generated", "interview_plan.approved", "interview_plan.updated"):
        assert action in actions


async def test_edits_must_stay_fair_and_grounded(client, fake_llm):
    owner, org_id, job_id = await _org_with_job(client)
    base = f"/api/organizations/{org_id}/jobs/{job_id}/plan"
    plan = (await client.post(f"{base}/generate", headers=_auth(owner))).json()
    edit = {k: plan[k] for k in ("duration_minutes", "competencies", "questions")}

    unfair = {**edit, "questions": [dict(q) for q in edit["questions"]]}
    unfair["questions"][0]["text"] = "Are you married, and does that affect your hours?"
    assert (await client.put(base, json=unfair, headers=_auth(owner))).status_code == 422

    ungrounded = {**edit, "competencies": [dict(c) for c in edit["competencies"]]}
    ungrounded["competencies"][0]["source_text"] = "Kubernetes"
    response = await client.put(base, json=ungrounded, headers=_auth(owner))
    assert response.status_code == 422
    assert "not grounded" in response.text


async def test_other_organizations_cannot_see_the_plan(client, fake_llm, sessionmaker):
    owner, org_id, job_id = await _org_with_job(client)
    await client.post(f"/api/organizations/{org_id}/jobs/{job_id}/plan/generate", headers=_auth(owner))

    outsider = _email("outsider")
    other_org = await _create_org(client, outsider, "Other Co")
    assert (await client.get(f"/api/organizations/{org_id}/jobs/{job_id}/plan",
                             headers=_auth(outsider))).status_code == 404
    assert (await client.get(f"/api/organizations/{other_org}/jobs/{job_id}/plan",
                             headers=_auth(outsider))).status_code == 404

    # Without an organization context the database returns no plans at all.
    async with sessionmaker() as session:
        assert (await session.execute(select(InterviewPlan))).scalars().all() == []
        assert (await session.execute(select(AuditLog))).scalars().all() == []
