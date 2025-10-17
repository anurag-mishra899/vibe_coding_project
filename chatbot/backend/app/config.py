"""Application configuration management."""

from functools import lru_cache
from pathlib import Path
from typing import Any, Dict

import yaml
from pydantic import BaseSettings, Field

from .prompts import FINANCE_ASSISTANT_PROMPT

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEVCONFIG_PATH = PROJECT_ROOT / "devconfig.yaml"
DEFAULT_SQLITE_PATH = PROJECT_ROOT / "data" / "chatbot.db"


class Settings(BaseSettings):
    """Container for environment-driven configuration."""

    system_prompt: str = Field(default=FINANCE_ASSISTANT_PROMPT, env="SYSTEM_PROMPT")

    # Database
    database_url: str = Field(
        default=f"sqlite:///{DEFAULT_SQLITE_PATH.as_posix()}",
        env="DATABASE_URL",
    )
    db_echo: bool = Field(default=False, env="DB_ECHO")

    azure_openai_api_key: str | None = Field(default=None, env="AZURE_OPENAI_API_KEY")
    azure_openai_endpoint: str | None = Field(
        default=None, env="AZURE_OPENAI_ENDPOINT"
    )
    azure_openai_deployment: str | None = Field(
        default=None, env="AZURE_OPENAI_DEPLOYMENT"
    )
    azure_openai_api_version: str = Field(
        default="2024-02-01", env="AZURE_OPENAI_API_VERSION"
    )

    # Auth
    jwt_secret_key: str = Field(default="change-me", env="JWT_SECRET_KEY")
    jwt_algorithm: str = Field(default="HS256", env="JWT_ALGORITHM")
    access_token_expire_minutes: int = Field(
        default=60, env="ACCESS_TOKEN_EXPIRE_MINUTES"
    )

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"

        @classmethod
        def customise_sources(cls, init_settings, env_settings, file_secret_settings):
            return (
                init_settings,
                yaml_config_settings,
                env_settings,
                file_secret_settings,
            )

    @property
    def azure_configured(self) -> bool:
        return (
            self.azure_openai_api_key is not None
            and self.azure_openai_endpoint is not None
            and self.azure_openai_deployment is not None
        )


def yaml_config_settings(settings_cls: type[BaseSettings]) -> Dict[str, Any]:
    if DEVCONFIG_PATH.exists():
        with DEVCONFIG_PATH.open("r", encoding="utf-8") as handle:
            data = yaml.safe_load(handle) or {}
            if isinstance(data, dict):
                return data.get("settings", data)
    return {}


@lru_cache
def get_settings() -> Settings:
    """Return a cached Settings instance."""
    return Settings()


__all__ = ["Settings", "get_settings"]
