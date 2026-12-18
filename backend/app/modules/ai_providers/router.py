"""Bring-your-own-key endpoints.

    GET    /api/ai-providers                     providers a key can be added for
    GET    /api/me/ai-credentials                the user's keys (hints only, never keys)
    POST   /api/me/ai-credentials                check a key, then save it encrypted
    PATCH  /api/me/ai-credentials/{id}           change the model or make it the default
    POST   /api/me/ai-credentials/{id}/check     check a saved key again
    DELETE /api/me/ai-credentials/{id}           remove a key
"""

import logging
import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, Response, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.crypto import decrypt_secret, encrypt_secret, secret_hint
from app.core.exceptions import ConflictError
from app.database import get_db
from app.models import AICredential, User
from app.modules.ai_providers.registry import PROVIDERS, get_provider_spec
from app.modules.ai_providers.schemas import (
    CredentialCheck,
    CredentialCreate,
    CredentialResponse,
    CredentialSaved,
    CredentialUpdate,
    ModelInfo,
    ProviderInfo,
)
from app.modules.ai_providers.service import (
    MAX_CREDENTIALS_PER_USER,
    KeyChecker,
    choose_model,
    get_credential,
    get_key_checker,
    list_credentials,
    make_default,
    promote_next_default,
    resolve_base_url,
)
from app.modules.auth.dependencies import get_current_user

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api", tags=["AI providers"])


def _models(options) -> list[ModelInfo]:
    return [ModelInfo(id=m.id, name=m.name) for m in options]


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
    check: KeyChecker = Depends(get_key_checker),
) -> CredentialSaved:
    spec = get_provider_spec(body.provider)
    base_url = await resolve_base_url(spec, body.base_url)
    api_key = body.api_key.get_secret_value()

    # Nothing is stored unless the provider accepts the key.
    available = await check(spec, base_url, api_key)
    model = choose_model(spec, body.model, available)

    result = await db.execute(
        select(AICredential).where(
            AICredential.user_id == user.id,
            AICredential.provider == spec.id,
            AICredential.base_url == base_url,
        )
    )
    credential = result.scalar_one_or_none()
    existing = await list_credentials(db, user.id)
    now = datetime.now(timezone.utc)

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
    credential.last_validated_at = now
    await db.flush()

    if body.make_default or not any(c.is_default for c in existing if c.id != credential.id):
        await make_default(db, credential)
    await db.refresh(credential)

    logger.info("AI key saved for user %s (provider %s, model %s)", user.id, spec.id, model)
    return CredentialSaved(
        credential=CredentialResponse.model_validate(credential),
        available_models=_models(available),
    )


@router.patch("/me/ai-credentials/{credential_id}", response_model=CredentialResponse)
async def update_credential(
    credential_id: uuid.UUID,
    body: CredentialUpdate,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    check: KeyChecker = Depends(get_key_checker),
) -> AICredential:
    credential = await get_credential(db, user.id, credential_id)
    if body.model is not None and body.model != credential.model:
        spec = get_provider_spec(credential.provider)
        available = await check(spec, credential.base_url, decrypt_secret(credential.encrypted_key))
        credential.model = choose_model(spec, body.model, available)
        credential.last_validated_at = datetime.now(timezone.utc)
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
    check: KeyChecker = Depends(get_key_checker),
) -> CredentialCheck:
    credential = await get_credential(db, user.id, credential_id)
    spec = get_provider_spec(credential.provider)
    available = await check(spec, credential.base_url, decrypt_secret(credential.encrypted_key))
    credential.last_validated_at = datetime.now(timezone.utc)
    await db.flush()
    return CredentialCheck(ok=True, available_models=_models(available))


@router.delete("/me/ai-credentials/{credential_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_credential(
    credential_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> Response:
    credential = await get_credential(db, user.id, credential_id)
    await db.delete(credential)
    await db.flush()
    await promote_next_default(db, user.id)
    logger.info("AI key removed for user %s (provider %s)", user.id, credential.provider)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
