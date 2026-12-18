import uuid
from datetime import datetime
from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field, SecretStr, field_validator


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


class CredentialCreate(BaseModel):
    provider: str = Field(..., max_length=32)
    # SecretStr keeps the key out of reprs, logs and tracebacks.
    api_key: SecretStr
    base_url: Optional[str] = Field(None, max_length=500)
    model: Optional[str] = Field(None, max_length=200)
    make_default: bool = False

    @field_validator("api_key")
    @classmethod
    def key_looks_like_a_key(cls, value: SecretStr) -> SecretStr:
        key = value.get_secret_value().strip()
        if not key:
            raise ValueError("API key is empty")
        if len(key) > 512 or any(ch.isspace() for ch in key):
            raise ValueError("API key should be a single line without spaces")
        return SecretStr(key)


class CredentialUpdate(BaseModel):
    model: Optional[str] = Field(None, min_length=1, max_length=200)
    is_default: Optional[Literal[True]] = None


class CredentialResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    provider: str
    base_url: str
    model: str
    key_hint: str
    is_default: bool
    last_validated_at: Optional[datetime]
    created_at: datetime


class CredentialSaved(BaseModel):
    credential: CredentialResponse
    available_models: list[ModelInfo]


class CredentialCheck(BaseModel):
    ok: bool
    available_models: list[ModelInfo]
