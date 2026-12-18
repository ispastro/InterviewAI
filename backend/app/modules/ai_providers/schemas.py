import uuid
from datetime import datetime
from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field, SecretStr


class ProviderInfo(BaseModel):
    id: str
    name: str
    key_url: Optional[str]
    key_prefix: Optional[str]
    default_base_url: Optional[str]
    custom_base_url: bool
    suggested_models: list[str]


class ModelInfo(BaseModel):
    id: str
    name: Optional[str] = None
    context_window: Optional[int] = None


class KeyInput(BaseModel):
    # SecretStr keeps the key out of reprs, logs and tracebacks.
    api_key: SecretStr = Field(..., max_length=2048)
    base_url: Optional[str] = Field(None, max_length=500)


class ModelDiscovery(BaseModel):
    models: list[ModelInfo]
    # False when the key or server cannot list models: the user types the model.
    listing_available: bool
    suggested_model: Optional[str]


class CredentialCreate(KeyInput):
    provider: str = Field(..., max_length=32)
    model: Optional[str] = Field(None, min_length=1, max_length=200)
    analysis_model: Optional[str] = Field(None, min_length=1, max_length=200)
    make_default: bool = False


class CredentialUpdate(BaseModel):
    model: Optional[str] = Field(None, min_length=1, max_length=200)
    # Send null to go back to using the conversation model for analysis too.
    analysis_model: Optional[str] = Field(None, min_length=1, max_length=200)
    is_default: Optional[Literal[True]] = None


class CredentialResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    provider: str
    base_url: str
    model: str
    analysis_model: Optional[str]
    key_hint: str
    is_default: bool
    status: str
    last_error: Optional[str]
    last_validated_at: Optional[datetime]
    created_at: datetime


class CredentialSaved(BaseModel):
    credential: CredentialResponse
    available_models: list[ModelInfo]


class CredentialCheck(BaseModel):
    ok: bool
    status: str
    message: Optional[str] = None
    available_models: list[ModelInfo] = []
