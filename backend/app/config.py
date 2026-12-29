"""Application configuration loaded from environment variables."""

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Twelve-factor application settings for SkateMap."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # Database (pooled URL for API; direct URL for Alembic migrations on Neon)
    database_url: str = "postgresql+asyncpg://postgres:postgres@localhost:5432/skate_map"
    database_direct_url: str | None = None
    db_pool_size: int = 5
    db_max_overflow: int = 5
    db_pool_timeout_seconds: int = 30
    db_prepared_statements: bool = True

    # Auth / JWT
    jwt_secret_key: str = "dev-only-insecure-secret-change-me"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 15
    refresh_token_expire_days: int = 14

    # Application
    app_env: str = "development"
    debug: bool = False
    log_level: str = "INFO"
    cors_origins: str = "http://localhost:5173,http://localhost:3000"

    # Rate limiting (Phase 0 in-memory; Phase 1 Postgres-backed)
    rate_limit_enabled: bool = True
    rate_limit_auth: str = "10/minute"
    rate_limit_write: str = "30/minute"

    # Spatial query guards
    max_viewport_limit: int = 200
    max_bbox_degrees: float = 2.0

    @property
    def cors_origins_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    @property
    def effective_direct_database_url(self) -> str:
        """Direct DB URL for migrations (falls back to database_url locally)."""
        return self.database_direct_url or self.database_url


@lru_cache
def get_settings() -> Settings:
    return Settings()
