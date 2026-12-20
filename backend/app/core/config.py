import secrets
from functools import lru_cache
from pathlib import Path

from cryptography.fernet import Fernet
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application configuration loaded from environment variables or .env file."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    APP_NAME: str = "OneSpace AI"
    APP_ENV: str = "development"
    DEBUG: bool = True
    FRONTEND_URL: str = "http://localhost:3000"
    BACKEND_URL: str = "http://localhost:8000"
    ALLOWED_ORIGINS: str = ""

    SECRET_KEY: str = "dev-secret-key-change-in-production-onespace-ai-2026"
    ENCRYPTION_KEY: str = ""
    SESSION_COOKIE_NAME: str = "onespace_session"
    SESSION_MAX_AGE_SECONDS: int = 604800  # 7 days

    DATABASE_URL: str = "sqlite+aiosqlite:///./onespace_dev.db"
    REDIS_URL: str = ""

    GOOGLE_CLIENT_ID: str = ""
    GOOGLE_CLIENT_SECRET: str = ""
    GOOGLE_REDIRECT_URI: str = "http://localhost:8000/api/v1/auth/google/callback"

    ENABLE_DEV_AUTH: bool = True

    UPLOAD_DIR: str = "./uploads"
    MAX_UPLOAD_SIZE_BYTES: int = 5 * 1024 * 1024  # 5 MB

    def model_post_init(self, __context: object) -> None:
        if not self.ENCRYPTION_KEY:
            dev_key_file = Path(".dev_fernet.key")
            if self.APP_ENV == "development":
                if dev_key_file.exists():
                    self.ENCRYPTION_KEY = dev_key_file.read_text().strip()
                else:
                    key = Fernet.generate_key().decode()
                    dev_key_file.write_text(key)
                    self.ENCRYPTION_KEY = key
            else:
                raise ValueError("ENCRYPTION_KEY must be set in non-development environments")

        if self.APP_ENV != "development" and "dev-secret-key" in self.SECRET_KEY:
            raise ValueError("SECRET_KEY must be overridden in non-development environments")

        if self.APP_ENV == "development" and not self.SECRET_KEY:
            self.SECRET_KEY = secrets.token_urlsafe(48)

    @property
    def cors_origins(self) -> list[str]:
        origins = {self.FRONTEND_URL.rstrip("/")}
        if self.APP_ENV == "development":
            origins.update({"http://localhost:3000", "http://127.0.0.1:3000"})
        if self.ALLOWED_ORIGINS:
            for item in self.ALLOWED_ORIGINS.split(","):
                cleaned = item.strip().rstrip("/")
                if cleaned:
                    origins.add(cleaned)
        return sorted(origins)

    @property
    def effective_google_redirect_uri(self) -> str:
        default_local = "http://localhost:8000/api/v1/auth/google/callback"
        configured = (self.GOOGLE_REDIRECT_URI or "").strip()
        if configured and (
            configured != default_local
            or self.BACKEND_URL.rstrip("/") == "http://localhost:8000"
        ):
            return configured
        return f"{self.BACKEND_URL.rstrip('/')}/api/v1/auth/google/callback"

    @property
    def google_id_token_configured(self) -> bool:
        return bool(
            self.GOOGLE_CLIENT_ID
            and not self.GOOGLE_CLIENT_ID.startswith("your-google-client-id")
        )

    @property
    def google_redirect_oauth_configured(self) -> bool:
        return bool(
            self.google_id_token_configured
            and self.GOOGLE_CLIENT_SECRET
            and not self.GOOGLE_CLIENT_SECRET.startswith("your-google-client-secret")
        )

    @property
    def google_oauth_configured(self) -> bool:
        return self.google_id_token_configured


@lru_cache
def get_settings() -> Settings:
    return Settings()
