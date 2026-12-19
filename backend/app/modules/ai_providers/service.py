"""Bring your own key: check a key, store it safely, and hand out a ready provider.

How a key is checked before it is saved:

1. Tidy it (quotes, ``Bearer``, ``NAME=`` from a .env line) and catch a key
   pasted under the wrong provider.
2. List the models it can use. Free, and it rejects a dead key at once. Some
   keys may chat but not list (OpenAI keys restricted to chat only, servers
   without /models); for those the user names the model.
3. Probe the chosen model with a tiny request (a few tokens, a tiny fraction
   of a cent). Listing models does not prove the account has credit or that
   the model can chat; without this, a key would save fine and then fail on
   the first interview question.

The rest of the platform calls ``get_provider_for_user`` and gets a
``ChatProvider`` for the user's key and model; it never sees the key.
"""

import logging
import uuid
from datetime import datetime, timezone
from typing import Callable, Literal, Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.core.crypto import decrypt_secret
from app.core.exceptions import AppError, NotFoundError, ValidationError
from app.core.rate_limit import SlidingWindowLimiter
from app.core.url_guard import ensure_public_url, normalize_base_url
from app.models import AICredential, CredentialStatus
from app.modules.ai_providers.anthropic_provider import AnthropicProvider
from app.modules.ai_providers.base import (
    ChatMessage,
    ChatProvider,
    ModelOption,
    ProviderAuthError,
    ProviderListingUnavailable,
    ProviderModelError,
    ProviderPermissionError,
    ProviderQuotaExceeded,
)
from app.modules.ai_providers.keys import clean_api_key, mismatch_hint
from app.modules.ai_providers.openai_compatible import OpenAICompatibleProvider
from app.modules.ai_providers.registry import PROVIDERS, ProviderSpec, get_provider_spec

logger = logging.getLogger(__name__)

MAX_CREDENTIALS_PER_USER = 10
PROBE_MESSAGES = [ChatMessage("user", "Reply with the single word: ready")]
# Enough for reasoning models to start; they may stop at the limit, which still
# proves the key can run the model.
PROBE_MAX_TOKENS = 32

# Every check calls the provider with the user's key: cap them so the endpoint
# cannot be used to test lists of stolen keys.
key_check_limiter = SlidingWindowLimiter(limit=20, window_seconds=600)

ModelRole = Literal["conversation", "analysis"]
# (spec, api_key, base_url, model) -> provider. A dependency, so tests can swap it.
ProviderFactory = Callable[[ProviderSpec, str, str, str], ChatProvider]


def build_provider(spec: ProviderSpec, api_key: str, base_url: str, model: str = "") -> ChatProvider:
    if spec.protocol == "anthropic":
        return AnthropicProvider(api_key=api_key, model=model)
    return OpenAICompatibleProvider(
        spec, api_key=api_key, base_url=base_url, model=model,
        allow_private=settings.ALLOW_PRIVATE_AI_ENDPOINTS,
    )


def get_provider_factory() -> ProviderFactory:
    return build_provider


def limit_key_checks(user_id: uuid.UUID) -> None:
    key_check_limiter.hit(user_id, message="Too many key checks; wait a few minutes")


def prepare_key(spec: ProviderSpec, raw_key: str) -> str:
    key = clean_api_key(raw_key)
    if not key:
        raise ValidationError("API key is empty")
    if len(key) > 512 or any(ch.isspace() for ch in key):
        raise ValidationError("API key should be a single line without spaces")
    hint = mismatch_hint(spec.id, key, {p.id: p.name for p in PROVIDERS.values()})
    if hint:
        raise ProviderAuthError(hint)
    return key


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


async def discover_models(provider: ChatProvider) -> Optional[list[ModelOption]]:
    """The chat models a key can use, or None when this key or server cannot list them."""
    try:
        return await provider.list_models()
    except (ProviderPermissionError, ProviderListingUnavailable):
        return None


def suggest_model(spec: ProviderSpec, models: Optional[list[ModelOption]]) -> Optional[str]:
    ids = [m.id for m in models or []]
    for suggested in spec.suggested_models:
        if suggested in ids:
            return suggested
    return ids[0] if len(ids) == 1 else None


def require_model(spec: ProviderSpec, requested: Optional[str], models: Optional[list[ModelOption]]) -> str:
    """The model to save. Never a guess: the request, a suggestion, or the only option."""
    if requested:
        if models and requested not in {m.id for m in models}:
            raise ProviderModelError(f"{spec.name} does not offer the model '{requested}' to this key")
        return requested
    suggestion = suggest_model(spec, models)
    if suggestion:
        return suggestion
    raise ValidationError("Choose a model", "List the key's models first, then pick one")


async def probe_model(factory: ProviderFactory, spec: ProviderSpec, api_key: str, base_url: str, model: str) -> None:
    """One tiny request that proves the key has credit and the model can chat."""
    await factory(spec, api_key, base_url, model).complete(PROBE_MESSAGES, max_tokens=PROBE_MAX_TOKENS)


def status_for(exc: Exception) -> Optional[CredentialStatus]:
    """What a failure says about the saved key; None for passing trouble."""
    if isinstance(exc, ProviderQuotaExceeded):
        return CredentialStatus.NO_CREDIT
    if isinstance(exc, ProviderAuthError):  # includes permission errors
        return CredentialStatus.INVALID_KEY
    if isinstance(exc, ProviderModelError):
        return CredentialStatus.MODEL_UNAVAILABLE
    return None


def record_failure(credential: AICredential, exc: AppError) -> None:
    """Remember why a key stopped working, so the user sees it before the next interview."""
    status = status_for(exc)
    if status is not None:
        credential.status = status.value
    credential.last_error = exc.message[:300]


def record_success(credential: AICredential) -> None:
    credential.status = CredentialStatus.ACTIVE.value
    credential.last_error = None
    credential.last_validated_at = datetime.now(timezone.utc)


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
    for other in await list_credentials(db, credential.user_id):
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


def provider_for(
    credential: AICredential, role: ModelRole = "conversation", factory: ProviderFactory = build_provider
) -> ChatProvider:
    model = credential.model
    if role == "analysis" and credential.analysis_model:
        model = credential.analysis_model
    spec = get_provider_spec(credential.provider)
    return factory(spec, decrypt_secret(credential.encrypted_key), credential.base_url, model)


async def get_provider_for_user(
    db: AsyncSession,
    user_id: uuid.UUID,
    role: ModelRole = "conversation",
    credential_id: Optional[uuid.UUID] = None,
    factory: ProviderFactory = build_provider,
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
    return provider_for(credential, role, factory)
