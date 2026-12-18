"""Bring your own key: check a key, store it safely, and hand out a ready provider.

The rest of the platform calls ``get_provider_for_user`` and gets a
``ChatProvider`` for the user's chosen key and model; it never sees the key.
"""

import logging
import uuid
from typing import Awaitable, Callable, Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.core.crypto import decrypt_secret
from app.core.exceptions import NotFoundError, ValidationError
from app.core.url_guard import ensure_public_url, normalize_base_url
from app.models import AICredential
from app.modules.ai_providers.anthropic_provider import AnthropicProvider
from app.modules.ai_providers.base import ChatProvider, ModelOption, ProviderModelError
from app.modules.ai_providers.openai_compatible import OpenAICompatibleProvider
from app.modules.ai_providers.registry import ProviderSpec, get_provider_spec

logger = logging.getLogger(__name__)

MAX_CREDENTIALS_PER_USER = 10

# (spec, base_url, api_key) -> the models the key can use. Raises if the key is bad.
KeyChecker = Callable[[ProviderSpec, str, str], Awaitable[list[ModelOption]]]


def build_provider(spec: ProviderSpec, *, api_key: str, base_url: str, model: str = "") -> ChatProvider:
    if spec.protocol == "anthropic":
        return AnthropicProvider(api_key=api_key, model=model)
    return OpenAICompatibleProvider(
        spec,
        api_key=api_key,
        base_url=base_url,
        model=model,
        allow_private=settings.ALLOW_PRIVATE_AI_ENDPOINTS,
    )


async def check_key(spec: ProviderSpec, base_url: str, api_key: str) -> list[ModelOption]:
    return await build_provider(spec, api_key=api_key, base_url=base_url).list_models()


def get_key_checker() -> KeyChecker:
    """FastAPI dependency, so tests can swap in a checker that makes no network calls."""
    return check_key


async def resolve_base_url(spec: ProviderSpec, base_url: Optional[str]) -> str:
    allow_private = settings.ALLOW_PRIVATE_AI_ENDPOINTS
    if spec.custom_base_url:
        if not base_url:
            raise ValidationError(f"{spec.name} needs a base URL", "For example https://api.together.xyz/v1")
        return await ensure_public_url(base_url, allow_private=allow_private)
    if base_url and normalize_base_url(base_url, allow_private=True) != spec.default_base_url:
        raise ValidationError(
            f"The base URL for {spec.name} is fixed",
            "Choose 'Other (OpenAI-compatible)' to use a different endpoint",
        )
    return spec.default_base_url


def choose_model(spec: ProviderSpec, requested: Optional[str], available: list[ModelOption]) -> str:
    ids = [m.id for m in available]
    if requested:
        # Some self-hosted servers list nothing; trust the user there.
        if ids and requested not in ids:
            raise ProviderModelError(f"{spec.name} does not offer the model '{requested}' to this key")
        return requested
    for suggested in spec.suggested_models:
        if suggested in ids:
            return suggested
    if ids:
        return ids[0]
    raise ValidationError(f"{spec.name} listed no models for this key", "Name the model to use")


async def list_credentials(db: AsyncSession, user_id: uuid.UUID) -> list[AICredential]:
    result = await db.execute(
        select(AICredential)
        .where(AICredential.user_id == user_id)
        .order_by(AICredential.is_default.desc(), AICredential.created_at)
    )
    return list(result.scalars())


async def get_credential(db: AsyncSession, user_id: uuid.UUID, credential_id: uuid.UUID) -> AICredential:
    result = await db.execute(
        select(AICredential).where(AICredential.id == credential_id, AICredential.user_id == user_id)
    )
    credential = result.scalar_one_or_none()
    if credential is None:
        raise NotFoundError("AI provider key not found")
    return credential


async def make_default(db: AsyncSession, credential: AICredential) -> None:
    others = await list_credentials(db, credential.user_id)
    for other in others:
        if other.id != credential.id and other.is_default:
            other.is_default = False
    # Clear the old default first: at most one default per user is enforced by an index.
    await db.flush()
    credential.is_default = True
    await db.flush()


async def promote_next_default(db: AsyncSession, user_id: uuid.UUID) -> None:
    remaining = await list_credentials(db, user_id)
    if remaining and not any(c.is_default for c in remaining):
        await make_default(db, remaining[-1])


async def get_provider_for_user(
    db: AsyncSession, user_id: uuid.UUID, credential_id: Optional[uuid.UUID] = None
) -> ChatProvider:
    """A provider for the user's chosen key (their default unless one is named)."""
    if credential_id is not None:
        credential = await get_credential(db, user_id, credential_id)
    else:
        result = await db.execute(
            select(AICredential).where(AICredential.user_id == user_id, AICredential.is_default.is_(True))
        )
        credential = result.scalar_one_or_none()
        if credential is None:
            raise NotFoundError("Add an AI provider key to start interviewing")
    spec = get_provider_spec(credential.provider)
    return build_provider(
        spec,
        api_key=decrypt_secret(credential.encrypted_key),
        base_url=credential.base_url,
        model=credential.model,
    )
