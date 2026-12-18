"""Tests for JWT validation and account checks in app.modules.auth.dependencies."""

import time

import jwt
import pytest
import pytest_asyncio
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.config import settings
from app.core.exceptions import AuthError
from app.database import Base
from app.models.user import User
from app.modules.auth.dependencies import decode_jwt_token, get_or_create_user


def _token(**claims) -> str:
    return jwt.encode(claims, settings.JWT_SECRET, algorithm=settings.JWT_ALGORITHM)


def test_valid_token_is_accepted():
    now = int(time.time())
    payload = decode_jwt_token(_token(email="a@example.com", iat=now, exp=now + 60))
    assert payload["email"] == "a@example.com"


def test_token_without_expiry_is_rejected():
    with pytest.raises(AuthError):
        decode_jwt_token(_token(email="a@example.com", iat=int(time.time())))


def test_expired_token_is_rejected():
    now = int(time.time())
    with pytest.raises(AuthError):
        decode_jwt_token(_token(email="a@example.com", iat=now - 120, exp=now - 60))


def test_token_signed_with_wrong_secret_is_rejected():
    now = int(time.time())
    forged = jwt.encode(
        {"email": "a@example.com", "iat": now, "exp": now + 60},
        "a-completely-different-secret-of-32-chars!!",
        algorithm="HS256",
    )
    with pytest.raises(AuthError):
        decode_jwt_token(forged)


@pytest_asyncio.fixture
async def db():
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    session_factory = async_sessionmaker(engine, expire_on_commit=False)
    async with session_factory() as session:
        yield session
    await engine.dispose()


async def test_deactivated_user_is_refused(db):
    user = User.create_from_jwt(email="off@example.com", name="Off")
    user.is_active = False
    db.add(user)
    await db.flush()

    with pytest.raises(AuthError):
        await get_or_create_user(db, "off@example.com")
