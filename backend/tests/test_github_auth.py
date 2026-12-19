"""Sign in with GitHub.

The helpers are tested on their own. The endpoints run against real Postgres
(skipped unless TEST_DATABASE_URL and TEST_MIGRATION_DATABASE_URL are set, see
test_multi_tenancy.py) with GitHub replaced by a scripted fake, so nothing
leaves the machine.
"""

import uuid
from urllib.parse import parse_qs, urlparse

import jwt
import pytest
from sqlalchemy import select

from app.config import settings
from app.main import app
from app.models import User
from app.modules.auth.github import (
    GitHubError,
    GitHubProfile,
    _pkce_challenge,
    get_github_client,
    pick_verified_email,
    safe_next_path,
)
from tests.test_multi_tenancy import (  # noqa: F401  (fixtures are used by name)
    APP_URL,
    OWNER_URL,
    client,
    migrated_database,
    sessionmaker,
)

needs_postgres = pytest.mark.skipif(
    not (APP_URL and OWNER_URL),
    reason="Set TEST_DATABASE_URL and TEST_MIGRATION_DATABASE_URL to run the Postgres tests",
)

FRONTEND = "https://app.example.com"


# ------------------------------------------------------------------ helpers


def test_primary_verified_email_is_preferred():
    emails = [
        {"email": "Other@Example.com", "verified": True, "primary": False},
        {"email": "Main@Example.com", "verified": True, "primary": True},
    ]
    assert pick_verified_email(emails) == "main@example.com"


def test_unverified_emails_are_never_used():
    emails = [{"email": "spoof@example.com", "verified": False, "primary": True}]
    assert pick_verified_email(emails) is None


def test_a_verified_secondary_email_is_used_when_the_primary_is_unverified():
    emails = [
        {"email": "new@example.com", "verified": False, "primary": True},
        {"email": "old@example.com", "verified": True, "primary": False},
    ]
    assert pick_verified_email(emails) == "old@example.com"


@pytest.mark.parametrize(
    "value, expected",
    [
        ("/practice/123", "/practice/123"),
        (None, "/dashboard"),
        ("", "/dashboard"),
        ("https://evil.example.com", "/dashboard"),
        ("//evil.example.com", "/dashboard"),
        ("/\\evil.example.com", "/dashboard"),
    ],
)
def test_after_sign_in_only_same_site_paths_are_allowed(value, expected):
    assert safe_next_path(value) == expected


def test_pkce_challenge_matches_rfc_7636_example():
    verifier = "dBjftJeZ4CVP-mB92K27uhbUJU1p1r_wW1gFWFOEjXk"
    assert _pkce_challenge(verifier) == "E9Melhoa2OwvFrEMTJguCHaoeK1t8URWbuGJSstw-cM"


# ---------------------------------------------------------------- endpoints


class FakeGitHub:
    def __init__(self, profile: GitHubProfile):
        self.profile = profile
        self.codes = []  # (code, verifier) GitHub was asked to exchange

    async def exchange_code(self, code, code_verifier):
        self.codes.append((code, code_verifier))
        if code == "bad":
            raise GitHubError("github_code")
        return "gho_test_token"

    async def fetch_profile(self, token):
        assert token == "gho_test_token"
        return self.profile


def _profile(github_id=None, email=None, name="Ada Lovelace"):
    github_id = github_id or str(uuid.uuid4().int % 10**9)
    return GitHubProfile(id=github_id, login="ada", name=name, email=email or f"ada-{uuid.uuid4().hex[:8]}@example.com")


@pytest.fixture
def github_app(monkeypatch):
    monkeypatch.setattr(settings, "GITHUB_CLIENT_ID", "client-id")
    monkeypatch.setattr(settings, "GITHUB_CLIENT_SECRET", "client-secret")
    monkeypatch.setattr(settings, "FRONTEND_URL", FRONTEND)
    fake = FakeGitHub(_profile())
    app.dependency_overrides[get_github_client] = lambda: fake
    yield fake
    app.dependency_overrides.pop(get_github_client, None)


async def _start(client, next_path="/practice"):
    response = await client.get("/api/auth/github/login", params={"next": next_path})
    assert response.status_code == 302
    return parse_qs(urlparse(response.headers["location"]).query)


async def _sign_in(client, fake, code="good"):
    """Run the whole flow; returns the redirect to the frontend."""
    query = await _start(client)
    return await client.get("/api/auth/github/callback", params={"code": code, "state": query["state"][0]})


def _fragment(location: str) -> dict:
    return {k: v[0] for k, v in parse_qs(urlparse(location).fragment).items()}


@needs_postgres
async def test_sign_in_redirects_to_github_with_minimal_scopes_and_pkce(client, github_app):
    query = await _start(client)
    assert query["client_id"] == ["client-id"]
    assert query["scope"] == ["read:user user:email"]
    assert query["code_challenge_method"] == ["S256"]
    assert query["redirect_uri"] == [settings.github_callback_url]
    assert len(query["state"][0]) >= 32


@needs_postgres
async def test_sign_in_is_refused_when_github_is_not_configured(client, monkeypatch):
    monkeypatch.setattr(settings, "GITHUB_CLIENT_ID", "")
    monkeypatch.setattr(settings, "FRONTEND_URL", FRONTEND)
    response = await client.get("/api/auth/github/login")
    assert response.headers["location"] == f"{FRONTEND}/login?error=github_unavailable"


@needs_postgres
async def test_first_sign_in_creates_the_account_and_hands_over_a_session(client, github_app, sessionmaker):
    response = await _sign_in(client, github_app)
    assert response.status_code == 302
    location = response.headers["location"]
    assert location.startswith(f"{FRONTEND}/auth/callback#")
    fragment = _fragment(location)
    assert fragment["next"] == "/practice"
    # The verifier from the cookie reached GitHub with the code.
    assert github_app.codes[0][0] == "good" and github_app.codes[0][1]

    exchanged = await client.post("/api/auth/github/exchange", json={"code": fragment["code"]})
    assert exchanged.status_code == 200, exchanged.text
    token = exchanged.json()["access_token"]

    me = await client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me.status_code == 200
    assert me.json()["email"] == github_app.profile.email
    assert me.json()["oauth_provider"] == "github"

    async with sessionmaker() as session:
        users = (await session.execute(select(User).where(User.oauth_subject == github_app.profile.id))).scalars().all()
    assert len(users) == 1


@needs_postgres
async def test_signing_in_again_finds_the_same_account_even_after_an_email_change(client, github_app, sessionmaker):
    await _sign_in(client, github_app)
    first_email = github_app.profile.email
    github_app.profile = GitHubProfile(
        id=github_app.profile.id, login="ada", name="Ada", email=f"renamed-{uuid.uuid4().hex[:8]}@example.com"
    )
    await _sign_in(client, github_app)
    async with sessionmaker() as session:
        users = (await session.execute(select(User).where(User.oauth_subject == github_app.profile.id))).scalars().all()
    assert [u.email for u in users] == [first_email]


@needs_postgres
async def test_an_existing_account_with_the_same_verified_email_is_linked(client, github_app, sessionmaker):
    email = f"linked-{uuid.uuid4().hex[:8]}@example.com"
    async with sessionmaker() as session:
        session.add(User(email=email, name="Existing", is_active=True))
        await session.commit()
    github_app.profile = _profile(email=email)

    await _sign_in(client, github_app)
    async with sessionmaker() as session:
        users = (await session.execute(select(User).where(User.email == email))).scalars().all()
    assert len(users) == 1
    assert (users[0].oauth_provider, users[0].oauth_subject) == ("github", github_app.profile.id)
    assert users[0].name == "Existing"


@needs_postgres
async def test_an_email_owned_by_another_github_account_is_not_taken_over(client, github_app):
    github_app.profile = _profile(email=f"taken-{uuid.uuid4().hex[:8]}@example.com")
    await _sign_in(client, github_app)
    github_app.profile = _profile(email=github_app.profile.email)  # same email, different GitHub user

    response = await _sign_in(client, github_app)
    assert response.headers["location"] == f"{FRONTEND}/login?error=github_conflict"


@needs_postgres
async def test_a_github_account_without_a_verified_email_is_refused(client, github_app):
    github_app.profile = GitHubProfile(id="424242" + uuid.uuid4().hex[:4], login="x", name=None, email=None)
    response = await _sign_in(client, github_app)
    assert response.headers["location"] == f"{FRONTEND}/login?error=github_email"


@needs_postgres
async def test_a_callback_with_the_wrong_state_is_refused(client, github_app):
    await _start(client)
    response = await client.get("/api/auth/github/callback", params={"code": "good", "state": "forged"})
    assert response.headers["location"] == f"{FRONTEND}/login?error=github_state"
    assert github_app.codes == []


@needs_postgres
async def test_a_callback_without_the_state_cookie_is_refused(client, github_app):
    query = await _start(client)
    client.cookies.clear()
    response = await client.get("/api/auth/github/callback", params={"code": "good", "state": query["state"][0]})
    assert response.headers["location"] == f"{FRONTEND}/login?error=github_state"


@needs_postgres
async def test_cancelling_on_github_returns_to_the_login_page(client, github_app):
    response = await client.get("/api/auth/github/callback", params={"error": "access_denied"})
    assert response.headers["location"] == f"{FRONTEND}/login?error=github_denied"


@needs_postgres
async def test_an_expired_github_code_is_reported(client, github_app):
    response = await _sign_in(client, github_app, code="bad")
    assert response.headers["location"] == f"{FRONTEND}/login?error=github_code"


@needs_postgres
async def test_a_login_code_works_only_once(client, github_app):
    code = _fragment((await _sign_in(client, github_app)).headers["location"])["code"]
    assert (await client.post("/api/auth/github/exchange", json={"code": code})).status_code == 200
    assert (await client.post("/api/auth/github/exchange", json={"code": code})).status_code == 401


@needs_postgres
async def test_a_session_token_is_not_accepted_as_a_login_code(client, github_app):
    code = _fragment((await _sign_in(client, github_app)).headers["location"])["code"]
    session = (await client.post("/api/auth/github/exchange", json={"code": code})).json()["access_token"]
    assert (await client.post("/api/auth/github/exchange", json={"code": session})).status_code == 401


@needs_postgres
async def test_an_expired_login_code_is_refused(client, github_app):
    code = _fragment((await _sign_in(client, github_app)).headers["location"])["code"]
    claims = jwt.decode(code, settings.JWT_SECRET, algorithms=[settings.JWT_ALGORITHM], audience="login-code")
    claims["exp"] = claims["iat"] - 1
    stale = jwt.encode(claims, settings.JWT_SECRET, algorithm=settings.JWT_ALGORITHM)
    assert (await client.post("/api/auth/github/exchange", json={"code": stale})).status_code == 401


@needs_postgres
async def test_a_deactivated_account_cannot_sign_in(client, github_app, sessionmaker):
    await _sign_in(client, github_app)
    async with sessionmaker() as session:
        user = (await session.execute(select(User).where(User.oauth_subject == github_app.profile.id))).scalar_one()
        user.is_active = False
        await session.commit()
    response = await _sign_in(client, github_app)
    assert response.headers["location"] == f"{FRONTEND}/login?error=account_disabled"
