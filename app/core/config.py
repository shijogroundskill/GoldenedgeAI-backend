from pydantic import field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",  # e.g. old DATABASE_URL after switching to MongoDB
    )

    # development | production
    environment: str = "development"

    # MongoDB connection (e.g. mongodb://127.0.0.1:27017 or mongodb+srv://user:pass@cluster/...)
    mongodb_url: str = "mongodb://127.0.0.1:27017"
    mongodb_db_name: str = "goldenedge_ai"
    # Production: set MONGODB_TLS_DISABLE_OCSP=true if Atlas still fails after certifi + dev OCSP bypass.
    mongodb_tls_disable_ocsp: bool = False
    # Development-only last resort for broken TLS stacks (never use in production).
    mongodb_tls_insecure: bool = False

    # Use a long random secret in production (openssl rand -hex 32)
    jwt_secret: str = "dev-secret-change-me"
    jwt_algorithm: str = "HS256"
    jwt_expires_minutes: int = 60 * 24 * 7

    # Seed the first admin when `admins` collection is empty (change password in production).
    admin_username: str = ""
    admin_password: str = ""
    # Dev recovery: if an admin with ADMIN_USERNAME already exists but the password is wrong,
    # set true once so startup overwrites password_hash from ADMIN_PASSWORD. Then set false.
    admin_sync_password_on_startup: bool = False

    # Comma-separated origins, e.g. https://app.goldenedge.ai,https://goldenedge.ai
    # In development, if empty, localhost Flutter/web origins are allowed (see main.py).
    cors_origins: str = ""

    # Base URL used in emails (password reset, verify). No trailing slash.
    public_app_url: str = "http://127.0.0.1:8000"

    # If true, login is rejected until POST /auth/verify-email succeeds
    email_verification_required: bool = False

    # SMTP — leave host empty to skip sending (dev). Configure for production.
    smtp_host: str = ""
    smtp_port: int = 587
    smtp_user: str = ""
    smtp_password: str = ""
    smtp_from: str = ""
    smtp_use_tls: bool = True

    @field_validator("jwt_secret")
    @classmethod
    def jwt_not_empty(cls, v: str) -> str:
        if not v or not v.strip():
            raise ValueError("JWT_SECRET must not be empty")
        return v

    @model_validator(mode="after")
    def production_checks(self):
        if self.environment.lower() == "production":
            if len(self.jwt_secret) < 32:
                raise ValueError("JWT_SECRET must be at least 32 characters when ENVIRONMENT=production")
            if self.jwt_secret in ("dev-secret-change-me", "change-me"):
                raise ValueError("JWT_SECRET must be changed from default in production")
            if not self.cors_origins.strip():
                raise ValueError("CORS_ORIGINS must list allowed origins in production (comma-separated)")
        return self

    def cors_origin_list(self) -> list[str]:
        raw = self.cors_origins.strip()
        if not raw:
            return []
        return [x.strip() for x in raw.split(",") if x.strip()]


settings = Settings()
