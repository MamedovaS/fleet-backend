"""Application configuration.

Pattern: **Singleton** — ``get_settings()`` is cached with ``lru_cache`` so the whole
application shares exactly one immutable ``AppConfig`` instance (environment-based
infrastructure settings). Business settings stored in the DB are served by
``app.services.settings_service.SettingsProvider`` (also a Singleton).
"""
from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class AppConfig(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="FLEET_", env_file=".env", extra="ignore")

    app_name: str = "Fleet Management System"
    api_prefix: str = "/api/v1"
    database_url: str = "sqlite:///./fleet.db"
    secret_key: str = "change-me-in-production-fleet-secret-key"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 60 * 12
    bcrypt_rounds: int = 12
    cors_origins: list[str] = ["http://localhost:5173", "http://127.0.0.1:5173"]
    seed_demo_data: bool = True
    enable_scheduler: bool = True
    notification_check_interval_seconds: int = 3600


@lru_cache
def get_settings() -> AppConfig:
    return AppConfig()
