"""Encryption at rest for secrets users give us, such as their AI API keys.

Fernet gives authenticated encryption (AES-128-CBC with an HMAC), so a value
that was tampered with fails to decrypt instead of decrypting to garbage.
``CREDENTIALS_ENCRYPTION_KEY`` holds one or more keys, comma-separated: the
first encrypts, all of them decrypt. To rotate, put a new key first, re-save
the stored secrets, then drop the old key.
"""

from functools import lru_cache

from cryptography.fernet import Fernet, InvalidToken, MultiFernet

from app.config import settings
from app.core.exceptions import ConfigurationError


def load_fernet(key_setting: str) -> MultiFernet:
    keys = [part.strip() for part in key_setting.split(",") if part.strip()]
    if not keys:
        raise ConfigurationError(
            "Encryption is not configured",
            "Set CREDENTIALS_ENCRYPTION_KEY to store API keys",
        )
    try:
        return MultiFernet([Fernet(key.encode()) for key in keys])
    except (ValueError, TypeError) as exc:
        raise ConfigurationError(
            "CREDENTIALS_ENCRYPTION_KEY is not a valid Fernet key",
            "Each key must be 32 url-safe base64-encoded bytes",
        ) from exc


@lru_cache(maxsize=4)
def _fernet_for(key_setting: str) -> MultiFernet:
    return load_fernet(key_setting)


def _fernet() -> MultiFernet:
    # Keyed on the setting's value, so a changed setting (tests, rotation on
    # restart) is picked up without serving a stale cipher.
    return _fernet_for(settings.CREDENTIALS_ENCRYPTION_KEY)


def encrypt_secret(plaintext: str) -> str:
    return _fernet().encrypt(plaintext.encode()).decode()


def decrypt_secret(token: str) -> str:
    try:
        return _fernet().decrypt(token.encode()).decode()
    except InvalidToken as exc:
        raise ConfigurationError(
            "A stored API key could not be decrypted",
            "The encryption key may have changed; the key needs to be added again",
        ) from exc


def secret_hint(secret: str) -> str:
    """The last four characters, enough to tell keys apart without exposing them."""
    return secret[-4:] if len(secret) >= 12 else ""
