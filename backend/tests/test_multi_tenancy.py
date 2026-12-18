"""Tenant isolation, roles and audit logging, tested against real Postgres.

Row-level security only exists in Postgres, so these tests need a database.
They are skipped unless both URLs are set:

    TEST_DATABASE_URL            restricted app role (row-level security applies)
    TEST_MIGRATION_DATABASE_URL  schema owner, used to run migrations

Example with the local Docker Compose database:

    TEST_DATABASE_URL=postgresql+asyncpg://interviewme_app:interviewme_app_dev_password@localhost:5432/interviewme
    TEST_MIGRATION_DATABASE_URL=postgresql+asyncpg://interviewme:interviewme_dev_password@localhost:5432/interviewme
"""

import os
import subprocess
import sys
import uuid
from pathlib import Path

import httpx
import pytest
import pytest_asyncio
from sqlalchemy import select, text
from sqlalchemy.exc import DBAPIError
from sqlalchemy.ext.asyncio import create_async_engine
from sqlalchemy.pool import NullPool

from app.core.tenancy import set_tenant_context
from app.database import get_db, make_sessionmaker
from app.main import app
from app.models import AuditLog, Interview, Job, User
from app.modules.auth.dependencies import create_test_token

APP_URL = os.getenv("TEST_DATABASE_URL")
OWNER_URL = os.getenv("TEST_MIGRATION_DATABASE_URL")

pytestmark = pytest.mark.skipif(
    not (APP_URL and OWNER_URL),
    reason="Set TEST_DATABASE_URL and TEST_MIGRATION_DATABASE_URL to run the Postgres tests",
)

BACKEND_DIR = Path(__file__).resolve().parent.parent


@pytest.fixture(scope="session", autouse=True)
def migrated_database():
    if not (APP_URL and OWNER_URL):
        return
    env = {**os.environ, "MIGRATION_DATABASE_URL": OWNER_URL}
    subprocess.run([sys.executable, "-m", "alembic", "upgrade", "head"], cwd=BACKEND_DIR, env=env, check=True)


@pytest_asyncio.fixture
async def sessionmaker():
    engine = create_async_engine(APP_URL, poolclass=NullPool)
    yield make_sessionmaker(engine)
    await engine.dispose()


@pytest_asyncio.fixture
async def client(sessionmaker):
    async def override_get_db():
        async with sessionmaker() as session:
            try:
                yield session
                await session.commit()
            except Exception:
                await session.rollback()
                raise

    app.dependency_overrides[get_db] = override_get_db
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as http:
        yield http
    app.dependency_overrides.pop(get_db, None)


def _auth(email: str) -> dict:
    return {"Authorization": f"Bearer {create_test_token(email=email, name=email.split('@')[0])}"}


def _email(label: str) -> str:
    return f"{label}-{uuid.uuid4().hex[:8]}@example.com"


async def _create_org(client, email: str, name: str = "Acme Hiring") -> str:
    response = await client.post("/api/organizations", json={"name": name}, headers=_auth(email))
    assert response.status_code == 201, response.text
    return response.json()["id"]


async def _create_job(client, email: str, org_id: str, title: str = "Backend Engineer"):
    return await client.post(
        f"/api/organizations/{org_id}/jobs",
        json={
            "title": title,
            "description": "Build and run the services behind our hiring platform.",
            "requirements": ["Python", "PostgreSQL"],
            "culture_values": ["Ownership"],
        },
        headers=_auth(email),
    )


async def _sign_in(client, email: str) -> None:
    """Members must have an account before they can be added."""
    response = await client.get("/api/auth/me", headers=_auth(email))
    assert response.status_code == 200, response.text


async def test_app_role_cannot_bypass_row_level_security(sessionmaker):
    async with sessionmaker() as session:
        row = (await session.execute(
            text("SELECT rolsuper, rolbypassrls FROM pg_roles WHERE rolname = current_user")
        )).one()
    assert row.rolsuper is False
    assert row.rolbypassrls is False


async def test_creator_becomes_owner_and_sees_organization(client):
    owner = _email("owner")
    org_id = await _create_org(client, owner)

    listed = await client.get("/api/organizations", headers=_auth(owner))
    assert listed.status_code == 200
    assert [(o["id"], o["role"]) for o in listed.json()] == [(org_id, "owner")]

    detail = await client.get(f"/api/organizations/{org_id}", headers=_auth(owner))
    assert detail.status_code == 200
    assert detail.json()["role"] == "owner"


async def test_outsider_gets_not_found_for_another_organization(client):
    owner, outsider = _email("owner"), _email("outsider")
    org_id = await _create_org(client, owner)
    job_id = (await _create_job(client, owner, org_id)).json()["id"]

    for path in (f"/api/organizations/{org_id}", f"/api/organizations/{org_id}/jobs",
                 f"/api/organizations/{org_id}/jobs/{job_id}"):
        response = await client.get(path, headers=_auth(outsider))
        assert response.status_code == 404, path

    assert (await client.get("/api/organizations", headers=_auth(outsider))).json() == []


async def test_database_hides_other_organizations_rows_without_any_filter(client, sessionmaker):
    owner_a, owner_b = _email("a"), _email("b")
    org_a = await _create_org(client, owner_a, "Org A")
    org_b = await _create_org(client, owner_b, "Org B")
    await _create_job(client, owner_a, org_a, "Job at A")
    await _create_job(client, owner_b, org_b, "Job at B")

    async with sessionmaker() as session:
        user_b = (await session.execute(select(User).where(User.email == owner_b))).scalar_one()
        await set_tenant_context(session, user_id=user_b.id, organization_id=uuid.UUID(org_b))
        titles = (await session.execute(select(Job.title))).scalars().all()
    assert titles == ["Job at B"]


async def test_no_tenant_context_sees_no_tenant_rows(client, sessionmaker):
    owner = _email("owner")
    org_id = await _create_org(client, owner)
    await _create_job(client, owner, org_id)

    async with sessionmaker() as session:
        assert (await session.execute(select(Job))).scalars().all() == []
        assert (await session.execute(select(AuditLog))).scalars().all() == []


async def test_cannot_write_rows_into_another_organization(client, sessionmaker):
    owner_a, owner_b = _email("a"), _email("b")
    org_a = await _create_org(client, owner_a, "Org A")
    org_b = await _create_org(client, owner_b, "Org B")

    async with sessionmaker() as session:
        user_b = (await session.execute(select(User).where(User.email == owner_b))).scalar_one()
        await set_tenant_context(session, user_id=user_b.id, organization_id=uuid.UUID(org_b))
        session.add(Job(organization_id=uuid.UUID(org_a), title="Planted", description="x" * 30))
        with pytest.raises(DBAPIError, match="row-level security"):
            await session.flush()


async def test_tenant_context_survives_a_commit(client, sessionmaker):
    owner = _email("owner")
    org_id = await _create_org(client, owner)
    await _create_job(client, owner, org_id)

    async with sessionmaker() as session:
        user = (await session.execute(select(User).where(User.email == owner))).scalar_one()
        await set_tenant_context(session, user_id=user.id, organization_id=uuid.UUID(org_id))
        await session.commit()
        # A new transaction starts here; the context must be applied again.
        assert len((await session.execute(select(Job))).scalars().all()) == 1


async def test_roles_control_who_can_manage_jobs_and_members(client):
    owner, admin, viewer = _email("owner"), _email("admin"), _email("viewer")
    org_id = await _create_org(client, owner)
    for email in (admin, viewer):
        await _sign_in(client, email)

    members = f"/api/organizations/{org_id}/members"
    assert (await client.post(members, json={"email": admin, "role": "admin"}, headers=_auth(owner))).status_code == 201
    assert (await client.post(members, json={"email": viewer, "role": "viewer"}, headers=_auth(admin))).status_code == 201

    # Viewers can read but not write.
    assert (await _create_job(client, viewer, org_id)).status_code == 403
    assert (await client.get(f"/api/organizations/{org_id}/jobs", headers=_auth(viewer))).status_code == 200
    assert (await client.post(members, json={"email": _email("x"), "role": "viewer"},
                              headers=_auth(viewer))).status_code == 403

    # Admins cannot hand out ownership.
    await _sign_in(client, other := _email("other"))
    assert (await client.post(members, json={"email": other, "role": "owner"}, headers=_auth(admin))).status_code == 403

    # Adding someone twice is a conflict.
    assert (await client.post(members, json={"email": viewer, "role": "viewer"}, headers=_auth(owner))).status_code == 409

    listed = await client.get(members, headers=_auth(viewer))
    assert sorted(m["role"] for m in listed.json()) == ["admin", "owner", "viewer"]


async def test_job_update_and_candidates(client):
    owner = _email("owner")
    org_id = await _create_org(client, owner)
    job_id = (await _create_job(client, owner, org_id)).json()["id"]

    patched = await client.patch(f"/api/organizations/{org_id}/jobs/{job_id}",
                                 json={"status": "open"}, headers=_auth(owner))
    assert patched.status_code == 200
    assert patched.json()["status"] == "open"
    open_jobs = await client.get(f"/api/organizations/{org_id}/jobs?status=open", headers=_auth(owner))
    assert [j["id"] for j in open_jobs.json()] == [job_id]

    candidates = f"/api/organizations/{org_id}/candidates"
    body = {"full_name": "Sam Lee", "email": "Sam.Lee@Example.com"}
    created = await client.post(candidates, json=body, headers=_auth(owner))
    assert created.status_code == 201
    assert created.json()["email"] == "sam.lee@example.com"
    assert (await client.post(candidates, json=body, headers=_auth(owner))).status_code == 409

    found = await client.get(f"{candidates}?search=sam", headers=_auth(owner))
    assert [c["id"] for c in found.json()] == [created.json()["id"]]


async def test_writes_are_audited_and_the_log_is_append_only(client, sessionmaker):
    owner = _email("owner")
    org_id = await _create_org(client, owner)
    await _create_job(client, owner, org_id)

    logs = await client.get(f"/api/organizations/{org_id}/audit-logs", headers=_auth(owner))
    assert logs.status_code == 200
    assert {entry["action"] for entry in logs.json()} == {"organization.created", "job.created"}

    async with sessionmaker() as session:
        user = (await session.execute(select(User).where(User.email == owner))).scalar_one()
        await set_tenant_context(session, user_id=user.id, organization_id=uuid.UUID(org_id))
        updated = await session.execute(text("UPDATE audit_logs SET action = 'tampered'"))
        deleted = await session.execute(text("DELETE FROM audit_logs"))
        assert updated.rowcount == 0
        assert deleted.rowcount == 0


async def test_practice_interviews_stay_private_to_their_owner(client, sessionmaker):
    alice, bob = _email("alice"), _email("bob")
    for email in (alice, bob):
        await _sign_in(client, email)

    async with sessionmaker() as session:
        users = {u.email: u for u in (await session.execute(
            select(User).where(User.email.in_([alice, bob]))
        )).scalars()}

        await set_tenant_context(session, user_id=users[alice].id)
        session.add(Interview(user_id=users[alice].id))
        await session.commit()
        assert len((await session.execute(select(Interview))).scalars().all()) == 1

        await set_tenant_context(session, user_id=users[bob].id)
        assert (await session.execute(select(Interview))).scalars().all() == []
