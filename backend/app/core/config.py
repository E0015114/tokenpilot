"""Typed environment configuration with privacy-first, zero-paid-API safe defaults."""

from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

_REPO_ROOT = Path(__file__).resolve().parents[3]

LogLevel = Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"]


class Settings(BaseSettings):
    """Application settings loaded from environment variables and optional local `.env`."""

    model_config = SettingsConfigDict(
        env_file=(_REPO_ROOT / ".env", ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    app_env: str = Field(default="local_demo")
    log_level: LogLevel = Field(default="INFO")
    database_url: str = Field(
        default="postgresql+psycopg://tokenpilot:tokenpilot@localhost:5432/tokenpilot"
    )
    cors_origins: str = Field(default="http://localhost:5173")

    # Privacy & governance safe defaults (BRD v1.2 DEC-08 / NFR-004 / NFR-010)
    allow_raw_usage_payloads: bool = Field(default=False)
    enable_tier2_guardrails: bool = Field(default=False)
    enable_live_provider: bool = Field(default=False)
    live_provider_api_key: SecretStr | None = Field(default=None)

    @field_validator("log_level", mode="before")
    @classmethod
    def _normalize_log_level(cls, value: object) -> object:
        if isinstance(value, str):
            return value.strip().upper()
        return value

    @field_validator("live_provider_api_key", mode="before")
    @classmethod
    def _empty_secret_to_none(cls, value: object) -> object:
        if isinstance(value, str) and value.strip() == "":
            return None
        return value

    @property
    def cors_origins_list(self) -> list[str]:
        """Parse comma-separated CORS origins into a normalized list."""
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return cached runtime settings."""
    return Settings()
