"""Sign in with GitHub.

The flow, all on the backend so the client secret never reaches a browser:

1. ``GET /api/auth/github/login`` sets a short-lived signed cookie holding a
   random ``state`` and a PKCE verifier, then redirects to GitHub.
2. GitHub sends the user back to ``GET /api/auth/github/callback``. The state
   must match the cookie (no cross-site sign-in), the code is exchanged for a
   GitHub token, and the user's id and verified email are read. The GitHub
   token is used only for those two reads and is never stored.
3. The account is found by GitHub user id (it never changes), or linked by
   verified email, or created. The browser is sent to the frontend with a
   one-minute, single-use login code in the URL fragment, which servers and
   Referer headers never see.
4. The frontend posts that code to ``POST /api/auth/github/exchange`` and gets
   the session token, so the long-lived token never appears in a URL.

Only ``read:user`` and ``user:email`` are requested: no repository access.
"""

import base64
import hashlib
import hmac
import secrets
import time
import uuid
from dataclasses import dataclass
from typing import Optional
from urllib.parse import quote, urlencode

import httpx
import jwt
from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.responses import RedirectResponse
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.database import get_db
from app.models.user import User

PROVIDER = "github"
SCOPES = "read:user user:email"
STATE_COOKIE = "gh_oauth"
STATE_TTL_SECONDS = 600
LOGIN_CODE_TTL_SECONDS = 60
STATE_AUDIENCE = "github-oauth-state"
LOGIN_CODE_AUDIENCE = "login-code"

AUTHORIZE_URL = "https://github.com/login/oauth/authorize"
TOKEN_URL = "https://github.com/login/oauth/access_token"
API_URL = "https://api.github.com"

router = APIRouter(prefix="/api/auth/github", tags=["Authentication"])


# ---------------------------------------------------------------- GitHub API


class GitHubError(Exception):
    """GitHub refused or failed; ``reason`` is the short code shown to the frontend."""

    def __init__(self, reason: str):
        super().__init__(reason)
        self.reason = reason


@dataclass(frozen=True)
class GitHubProfile:
    id: str
    login: str
    name: Optional[str]
    email: Optional[str]  # the primary verified address, or any verified one


class GitHubClient:
    def __init__(self, timeout: float = 10.0):
        self.timeout = timeout

    async def exchange_code(self, code: str, code_verifier: str) -> str:
        async with httpx.AsyncClient(timeout=self.timeout) as http:
            response = await http.post(
                TOKEN_URL,
                headers={"Accept": "application/json"},
                data={
                    "client_id": settings.GITHUB_CLIENT_ID,
                    "client_secret": settings.GITHUB_CLIENT_SECRET,
                    "code": code,
                    "redirect_uri": settings.github_callback_url,
                    "code_verifier": code_verifier,
                },
            )
        if response.status_code != 200:
            raise GitHubError("github_unavailable")
        token = response.json().get("access_token")
        if not token:
            # e.g. bad_verification_code: the code expired or was already used.
            raise GitHubError("github_code")
        return token

    async def fetch_profile(self, token: str) -> GitHubProfile:
        headers = {
            "Accept": "application/vnd.github+json",
            "Authorization": f"Bearer {token}",
            "X-GitHub-Api-Version": "2022-11-28",
        }
        async with httpx.AsyncClient(base_url=API_URL, headers=headers, timeout=self.timeout) as http:
            user = await http.get("/user")
            emails = await http.get("/user/emails")
        if user.status_code != 200 or emails.status_code != 200:
            raise GitHubError("github_unavailable")
        data = user.json()
        return GitHubProfile(
            id=str(data["id"]),
            login=data.get("login") or "",
            name=data.get("name") or data.get("login"),
            email=pick_verified_email(emails.json()),
        )


def pick_verified_email(emails: list) -> Optional[str]:
    """Primary verified address first, then any verified one. Unverified ones are ignored."""
    verified = [e for e in emails if isinstance(e, dict) and e.get("verified") and e.get("email")]
    for entry in verified:
        if entry.get("primary"):
            return entry["email"].lower()
    return verified[0]["email"].lower() if verified else None


def get_github_client() -> GitHubClient:
    return GitHubClient()


# ------------------------------------------------------------ signed tokens


def _now() -> int:
    return int(time.time())


def _pkce_challenge(verifier: str) -> str:
    digest = hashlib.sha256(verifier.encode()).digest()
    return base64.urlsafe_b64encode(digest).rstrip(b"=").decode()


def safe_next_path(value: Optional[str]) -> str:
    """Only same-site paths, so sign-in can't be used to bounce people to another site."""
    if not value or not value.startswith("/") or value.startswith("//") or "\\" in value:
        return "/dashboard"
    return value[:512]


def issue_session_token(user: User) -> tuple[str, int]:
    """The bearer token the API accepts (see ``app.modules.auth.dependencies``)."""
    ttl = settings.SESSION_TTL_DAYS * 86400
    now = _now()
    payload = {
        "sub": str(user.id),
        "email": user.email,
        "name": user.name,
        "accounts": [{"provider": user.oauth_provider}] if user.oauth_provider else [],
        "iat": now,
        "exp": now + ttl,
    }
    return jwt.encode(payload, settings.JWT_SECRET, algorithm=settings.JWT_ALGORITHM), ttl


class _UsedCodes:
    """Remembers redeemed login codes until they expire, so each works once.

    Kept in memory: enough for a single API process. The code also expires
    after a minute, which bounds the window if several processes run.
    """

    def __init__(self):
        self._seen: dict[str, int] = {}

    def claim(self, jti: str, expires_at: int) -> bool:
        now = _now()
        self._seen = {k: v for k, v in self._seen.items() if v > now}
        if jti in self._seen:
            return False
        self._seen[jti] = expires_at
        return True


used_login_codes = _UsedCodes()


# ------------------------------------------------------------------ accounts


class AccountConflict(Exception):
    pass


async def find_or_create_github_user(db: AsyncSession, profile: GitHubProfile) -> User:
    # 1. Already signed in with this GitHub account before.
    user = (await db.execute(
        select(User).where(User.oauth_provider == PROVIDER, User.oauth_subject == profile.id)
    )).scalar_one_or_none()
    if user:
        if profile.name and not user.name:
            user.name = profile.name
        return user

    if not profile.email:
        raise GitHubError("github_email")

    # 2. An account with this verified email exists: link it, unless it already
    #    belongs to a different GitHub account.
    user = (await db.execute(select(User).where(User.email == profile.email))).scalar_one_or_none()
    if user:
        if user.oauth_provider == PROVIDER and user.oauth_subject != profile.id:
            raise AccountConflict()
        user.oauth_provider = PROVIDER
        user.oauth_subject = profile.id
        if profile.name and not user.name:
            user.name = profile.name
        return user

    # 3. New account.
    user = User(
        email=profile.email,
        name=profile.name,
        oauth_provider=PROVIDER,
        oauth_subject=profile.id,
        is_active=True,
    )
    db.add(user)
    await db.flush()
    return user


# -------------------------------------------------------------------- routes


def _frontend(path: str) -> str:
    return f"{settings.FRONTEND_URL.rstrip('/')}{path}"


def _fail(reason: str) -> RedirectResponse:
    response = RedirectResponse(_frontend(f"/login?error={quote(reason)}"), status_code=status.HTTP_302_FOUND)
    response.delete_cookie(STATE_COOKIE, path="/api/auth/github")
    return response


@router.get("/login", include_in_schema=True)
async def github_login(next: Optional[str] = None):
    """Start signing in: redirect to GitHub."""
    if not settings.github_sign_in_enabled:
        return _fail("github_unavailable")

    state = secrets.token_urlsafe(32)
    verifier = secrets.token_urlsafe(48)
    cookie = jwt.encode(
        {
            "state": state,
            "verifier": verifier,
            "next": safe_next_path(next),
            "aud": STATE_AUDIENCE,
            "iat": _now(),
            "exp": _now() + STATE_TTL_SECONDS,
        },
        settings.JWT_SECRET,
        algorithm=settings.JWT_ALGORITHM,
    )
    query = urlencode({
        "client_id": settings.GITHUB_CLIENT_ID,
        "redirect_uri": settings.github_callback_url,
        "scope": SCOPES,
        "state": state,
        "allow_signup": "true",
        "code_challenge": _pkce_challenge(verifier),
        "code_challenge_method": "S256",
    })
    response = RedirectResponse(f"{AUTHORIZE_URL}?{query}", status_code=status.HTTP_302_FOUND)
    response.set_cookie(
        STATE_COOKIE,
        cookie,
        max_age=STATE_TTL_SECONDS,
        httponly=True,
        secure=settings.is_production,
        samesite="lax",
        path="/api/auth/github",
    )
    return response


@router.get("/callback", include_in_schema=False)
async def github_callback(
    request: Request,
    code: Optional[str] = None,
    state: Optional[str] = None,
    error: Optional[str] = None,
    db: AsyncSession = Depends(get_db),
    github: GitHubClient = Depends(get_github_client),
):
    """GitHub sends the user back here."""
    if error:
        # The user pressed Cancel on GitHub's screen.
        return _fail("github_denied" if error == "access_denied" else "github_unavailable")

    raw_cookie = request.cookies.get(STATE_COOKIE)
    if not (code and state and raw_cookie):
        return _fail("github_state")
    try:
        saved = jwt.decode(
            raw_cookie,
            settings.JWT_SECRET,
            algorithms=[settings.JWT_ALGORITHM],
            audience=STATE_AUDIENCE,
            options={"require": ["exp", "state", "verifier"]},
        )
    except jwt.InvalidTokenError:
        return _fail("github_state")
    if not hmac.compare_digest(str(saved["state"]), state):
        return _fail("github_state")

    try:
        token = await github.exchange_code(code, saved["verifier"])
        profile = await github.fetch_profile(token)
        user = await find_or_create_github_user(db, profile)
    except GitHubError as e:
        return _fail(e.reason)
    except AccountConflict:
        return _fail("github_conflict")
    except httpx.HTTPError:
        return _fail("github_unavailable")

    if not user.is_active:
        return _fail("account_disabled")
    try:
        await db.commit()
    except IntegrityError:
        # Two first sign-ins for the same GitHub user at once: the other one won.
        await db.rollback()
        return _fail("github_retry")

    now = _now()
    login_code = jwt.encode(
        {
            "sub": str(user.id),
            "aud": LOGIN_CODE_AUDIENCE,
            "jti": secrets.token_urlsafe(16),
            "iat": now,
            "exp": now + LOGIN_CODE_TTL_SECONDS,
        },
        settings.JWT_SECRET,
        algorithm=settings.JWT_ALGORITHM,
    )
    fragment = urlencode({"code": login_code, "next": saved.get("next") or "/dashboard"})
    response = RedirectResponse(_frontend(f"/auth/callback#{fragment}"), status_code=status.HTTP_302_FOUND)
    response.delete_cookie(STATE_COOKIE, path="/api/auth/github")
    return response


class ExchangeRequest(BaseModel):
    code: str = Field(min_length=1, max_length=2048)


class SessionResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int


@router.post("/exchange", response_model=SessionResponse)
async def exchange_login_code(body: ExchangeRequest, db: AsyncSession = Depends(get_db)):
    """Trade the one-minute login code from the callback for a session token."""
    invalid = HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="This sign-in link has expired. Please sign in again.")
    try:
        claims = jwt.decode(
            body.code,
            settings.JWT_SECRET,
            algorithms=[settings.JWT_ALGORITHM],
            audience=LOGIN_CODE_AUDIENCE,
            options={"require": ["exp", "sub", "jti"]},
        )
        user_id = uuid.UUID(claims["sub"])
    except (jwt.InvalidTokenError, ValueError):
        raise invalid
    if not used_login_codes.claim(claims["jti"], int(claims["exp"])):
        raise invalid

    user = await db.get(User, user_id)
    if user is None or not user.is_active:
        raise invalid
    token, ttl = issue_session_token(user)
    return SessionResponse(access_token=token, expires_in=ttl)


@router.get("/status")
async def github_status():
    """Lets the frontend know whether GitHub sign-in is set up on this server."""
    return {"enabled": settings.github_sign_in_enabled}
