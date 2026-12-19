from pydantic_settings import BaseSettings, SettingsConfigDict
from typing import List


class Settings(BaseSettings):
    # The application connects as a non-superuser role so row-level security
    # applies. Migrations run as the schema owner via MIGRATION_DATABASE_URL
    # (falls back to DATABASE_URL when both roles are the same).
    DATABASE_URL: str
    MIGRATION_DATABASE_URL: str = ""
    JWT_SECRET: str
    JWT_ALGORITHM: str = "HS256"

    GROQ_API_KEY: str
    GROQ_MODEL: str = "llama-3.3-70b-versatile"
    GROQ_MAX_TOKENS: int = 2048
    GROQ_TEMPERATURE: float = 0.7

    # Users bring their own AI keys. They are encrypted at rest with these
    # Fernet keys (comma-separated: the first encrypts, all of them decrypt,
    # so a new key can be put in front and the old one retired later).
    # Generate one with:
    #   python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
    CREDENTIALS_ENCRYPTION_KEY: str = ""
    # A user-supplied base URL may only point at the public internet unless
    # this is on (for self-hosting next to a local model server such as Ollama).
    ALLOW_PRIVATE_AI_ENDPOINTS: bool = False

    # Upstash Redis (caching, sessions, rate limiting)
    UPSTASH_REDIS_REST_URL: str = ""
    UPSTASH_REDIS_REST_TOKEN: str = ""
    REDIS_ENABLED: bool = False
    CACHE_TTL_SECONDS: int = 3600  # 1 hour default

    # Upstash QStash (async job queue)
    QSTASH_TOKEN: str = ""
    QSTASH_CURRENT_SIGNING_KEY: str = ""
    QSTASH_NEXT_SIGNING_KEY: str = ""
    QSTASH_ENABLED: bool = False
    API_BASE_URL: str = "http://localhost:8000"  # For QStash webhooks

    # Sign in with GitHub (an OAuth App, free). Create one at
    # https://github.com/settings/developers with the callback URL
    #   {API_BASE_URL}/api/auth/github/callback
    GITHUB_CLIENT_ID: str = ""
    GITHUB_CLIENT_SECRET: str = ""
    # Where the frontend lives, so sign-in can send people back to it.
    FRONTEND_URL: str = "http://localhost:3000"
    # How long a session lasts before signing in again.
    SESSION_TTL_DAYS: int = 7

    CORS_ORIGINS: List[str] = ["http://localhost:3000", "http://localhost:3001"]
    ENVIRONMENT: str = "development"
    APP_DEBUG: bool = False

    MAX_INTERVIEWS_PER_USER_PER_DAY: int = 10
    MAX_WEBSOCKET_CONNECTIONS_PER_USER: int = 3

    MAX_FILE_SIZE_MB: int = 5
    ALLOWED_FILE_TYPES: List[str] = ["pdf", "docx", "txt"]

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    @property
    def is_development(self) -> bool:
        return self.ENVIRONMENT.lower() == "development"

    @property
    def is_production(self) -> bool:
        return self.ENVIRONMENT.lower() == "production"

    @property
    def github_sign_in_enabled(self) -> bool:
        return bool(self.GITHUB_CLIENT_ID and self.GITHUB_CLIENT_SECRET)

    @property
    def github_callback_url(self) -> str:
        return f"{self.API_BASE_URL.rstrip('/')}/api/auth/github/callback"

    @property
    def database_echo(self) -> bool:
        return self.is_development and self.APP_DEBUG


settings = Settings()


def validate_configuration():
    """Validate critical configuration on startup."""
    valid_prefixes = (
        "postgresql://", "postgresql+asyncpg://",
        "postgres://",  # Heroku format
        "sqlite+aiosqlite://",
    )
    if not settings.DATABASE_URL.startswith(valid_prefixes):
        raise ValueError(f"DATABASE_URL must start with one of {valid_prefixes}")

    if len(settings.JWT_SECRET) < 32:
        raise ValueError("JWT_SECRET must be at least 32 characters for security")

    if not settings.GROQ_API_KEY or settings.GROQ_API_KEY == "":
        raise ValueError("GROQ_API_KEY is required for AI functionality")

    if settings.CREDENTIALS_ENCRYPTION_KEY:
        from app.core.crypto import load_fernet
        load_fernet(settings.CREDENTIALS_ENCRYPTION_KEY)  # raises on a malformed key
    elif settings.is_production:
        raise ValueError("CREDENTIALS_ENCRYPTION_KEY is required in production")

    for origin in settings.CORS_ORIGINS:
        if not origin.startswith(("http://", "https://")):
            raise ValueError(f"CORS origin must start with http:// or https://. Got: {origin}")

    if settings.is_production:
        if settings.APP_DEBUG:
            raise ValueError("APP_DEBUG must be False in production")
        if "localhost" in str(settings.CORS_ORIGINS):
            print("⚠️  WARNING: localhost in CORS_ORIGINS in production environment")

    print(f"✅ Configuration validated — env: {settings.ENVIRONMENT}, model: {settings.GROQ_MODEL}")
