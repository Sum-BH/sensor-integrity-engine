"""LLM provider configuration (ADR-007: never hardcode a runtime). Same
shape as AIP's own central config module's Settings class, independently implemented --
zero code coupling, see docs/series/SERIES.md. Lives in sie_agent, not
sie_core, so sie_core stays the zero-LLM-dependency package it's documented
as in CLAUDE.md."""

from __future__ import annotations

from pydantic_settings import BaseSettings, SettingsConfigDict

from sie_core.paths import paths


class Settings(BaseSettings):
    """Overridable via SIE_LLM_* environment variables or a .env file at
    the repo root -- matches .env.example's existing names exactly."""

    model_config = SettingsConfigDict(
        env_prefix="SIE_LLM_", env_file=str(paths.root / ".env"), extra="ignore"
    )

    provider: str = "local"
    base_url: str = "http://localhost:11434/v1"
    api_key: str = ""
    model: str = "llama3.1:8b"


settings = Settings()
