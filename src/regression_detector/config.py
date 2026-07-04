"""Configuración por variables de entorno (nunca hardcodear secretos)."""

from __future__ import annotations

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    anthropic_api_key: str = ""
    google_api_key: str = ""
    slack_webhook_url: str = ""
