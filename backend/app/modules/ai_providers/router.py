"""Bring-your-own-key endpoints.

    GET    /api/ai-providers                         providers a key can be added for
    POST   /api/ai-providers/{provider}/models       list the chat models a pasted key can use (nothing saved)
    GET    /api/me/ai-credentials                    the user's keys (hints only, never keys)
    POST   /api/me/ai-credentials                    check a key and model, then save the key encrypted
    PATCH  /api/me/ai-credentials/{id}               change models or make it the default
    POST   /api/me/ai-credentials/{id}/check         check a saved key again and record the result
    DELETE /api/me/ai-credentials/{id}               remove a key

The intended flow: paste a key -> list its models -> pick one -> save.
"""

import logging
import uuid

from fastapi import APIRouter, Depends, Response, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.crypto import decrypt_secret, encrypt_secret, secret_hint
from app.core.exceptions import AppError, ConfigurationError, ConflictError
from app.database import get_db
from app.models import AICredential, CredentialStatus, User
from app.modules.ai_providers.base import ModelOption
from app.modules.ai_providers.registry import PROVIDERS, get_provider_spec
from app.modules.ai_providers.schemas import (
    CredentialCheck,
    CredentialCreate,
    CredentialResponse,
    CredentialSaved,
    CredentialUpdate,
    KeyInput,
    ModelDiscovery,
    ModelInfo,
    ProviderInfo,
)
from app.modules.ai_providers.service import (
    MAX_CREDENTIALS_PER_USER,
    ProviderFactory,
    discover_models,
    get_credential,
    get_provider_factory,
    limit_key_checks,
    list_credentials,
    make_default,
    prepare_key,
    probe_model,
    promote_next_default,
    record_failure,
    record_success,
    require_model,
    resolve_base_url,
    suggest_model,
)
from app.modules.auth.dependencies import get_current_user

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api", tags=["AI providers"])


def _models(options: list[ModelOption] | None) -> list[ModelInfo]:
    return [ModelInfo(id=m.id, name=m.name, context_window=m.context_window) for m in options or []]


@router.get("/ai-providers", response_model=list[ProviderInfo])
async def list_providers() -> list[ProviderInfo]:
    return [
        ProviderInfo(
            id=spec.id,
            name=spec.name,
            key_url=spec.key_url,
            key_prefix=spec.key_prefix,
            default_base_url=spec.default_base_url,
            custom_base_url=spec.custom_base_url,
            suggested_models=list(spec.suggested_models),
        )
        for spec in PROVIDERS.values()
    ]


@router.post("/ai-providers/{provider_id}/models", response_model=ModelDiscovery)
async def discover_key_models(
    provider_id: str,
    body: KeyInput,
    user: User = Depends(get_current_user),
    factory: ProviderFactory = Depends(get_provider_factory),
) -> ModelDiscovery:
    spec = get_provider_spec(provider_id)
    limit_key_checks(user.id)
    base_url = await resolve_base_url(spec, body.base_url)
    api_key = prepare_key(spec, body.api_key.get_secret_value())
    models = await discover_models(factory(spec, api_key, base_url, ""))
    return ModelDiscovery(
        models=_models(models),
        listing_available=models is not None,
        suggested_model=suggest_model(spec, models),
    )


@router.get("/me/ai-credentials", response_model=list[CredentialResponse])
async def list_my_credentials(
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[AICredential]:
    return await list_credentials(db, user.id)


@router.post("/me/ai-credentials", response_model=CredentialSaved, status_code=status.HTTP_201_CREATED)
async def save_credential(
    body: CredentialCreate,
    response: Response,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    factory: ProviderFactory = Depends(get_provider_factory),
) -> CredentialSaved:
    spec = get_provider_spec(body.provider)
    limit_key_checks(user.id)
    base_url = await resolve_base_url(spec, body.base_url)
    api_key = prepare_key(spec, body.api_key.get_secret_value())

    # Nothing is stored unless the key lists (or may skip listing) and the models answer.
    models = await discover_models(factory(spec, api_key, base_url, ""))
    model = require_model(spec, body.model, models)
    analysis_model = require_model(spec, body.analysis_model, models) if body.analysis_model else None
    for chosen in {model, analysis_model} - {None}:
        await probe_model(factory, spec, api_key, base_url, chosen)

    result = await db.execute(
        select(AICredential).where(
            AICredential.user_id == user.id,
            AICredential.provider == spec.id,
            AICredential.base_url == base_url,
        )
    )
    credential = result.scalar_one_or_none()
    existing = await list_credentials(db, user.id)
    if credential is None:
        if len(existing) >= MAX_CREDENTIALS_PER_USER:
            raise ConflictError(f"You can keep up to {MAX_CREDENTIALS_PER_USER} keys", "Remove one first")
        credential = AICredential(user_id=user.id, provider=spec.id, base_url=base_url, is_default=False)
        db.add(credential)
    else:
        # Pasting a key for a provider already saved replaces it.
        response.status_code = status.HTTP_200_OK

    credential.encrypted_key = encrypt_secret(api_key)
    credential.key_hint = secret_hint(api_key)
    credential.model = model
    credential.analysis_model = analysis_model
    record_success(credential)
    await db.flush()

    if body.make_default or not any(c.is_default for c in existing if c.id != credential.id):
        await make_default(db, credential)
    await db.refresh(credential)

    logger.info("AI key saved for user %s (provider %s, model %s)", user.id, spec.id, model)
    return CredentialSaved(credential=CredentialResponse.model_validate(credential), available_models=_models(models))


@router.patch("/me/ai-credentials/{credential_id}", response_model=CredentialResponse)
async def update_credential(
    credential_id: uuid.UUID,
    body: CredentialUpdate,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    factory: ProviderFactory = Depends(get_provider_factory),
) -> AICredential:
    credential = await get_credential(db, user.id, credential_id)
    spec = get_provider_spec(credential.provider)

    changed = {}
    if body.model is not None and body.model != credential.model:
        changed["model"] = body.model
    if "analysis_model" in body.model_fields_set and body.analysis_model != credential.analysis_model:
        changed["analysis_model"] = body.analysis_model
    if changed:
        limit_key_checks(user.id)
        api_key = decrypt_secret(credential.encrypted_key)
        for model in {v for v in changed.values() if v}:
            await probe_model(factory, spec, api_key, credential.base_url, model)
        for field, value in changed.items():
            setattr(credential, field, value)
        record_success(credential)

    if body.is_default:
        await make_default(db, credential)
    await db.flush()
    await db.refresh(credential)
    return credential


@router.post("/me/ai-credentials/{credential_id}/check", response_model=CredentialCheck)
async def check_credential(
    credential_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    factory: ProviderFactory = Depends(get_provider_factory),
) -> CredentialCheck:
    """Always answers 200 with the outcome, so the recorded status is saved even on failure."""
    credential = await get_credential(db, user.id, credential_id)
    spec = get_provider_spec(credential.provider)
    limit_key_checks(user.id)

    try:
        api_key = decrypt_secret(credential.encrypted_key)
    except ConfigurationError as exc:
        credential.status = CredentialStatus.NEEDS_REENTRY.value
        credential.last_error = exc.message
        await db.flush()
        return CredentialCheck(ok=False, status=credential.status, message=exc.message)

    try:
        models = await discover_models(factory(spec, api_key, credential.base_url, ""))
        for model in {credential.model, credential.analysis_model} - {None}:
            await probe_model(factory, spec, api_key, credential.base_url, model)
    except AppError as exc:
        record_failure(credential, exc)
        await db.flush()
        return CredentialCheck(ok=False, status=credential.status, message=exc.message)

    record_success(credential)
    await db.flush()
    return CredentialCheck(ok=True, status=credential.status, available_models=_models(models))


@router.delete("/me/ai-credentials/{credential_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_credential(
    credential_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> Response:
    credential = await get_credential(db, user.id, credential_id)
    provider = credential.provider
    await db.delete(credential)
    await db.flush()
    await promote_next_default(db, user.id)
    logger.info("AI key removed for user %s (provider %s)", user.id, provider)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
