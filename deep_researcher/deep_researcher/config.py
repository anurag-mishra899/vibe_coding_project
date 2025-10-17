from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from dotenv import load_dotenv
import os


@dataclass(slots=True)
class AzureSettings:
    """Configuration required to talk to Azure OpenAI."""

    api_key: str
    endpoint: str
    api_version: str
    chat_deployment: str
    embedding_deployment: str


@dataclass(slots=True)
class Settings:
    """Application level settings."""

    azure: AzureSettings
    ppt_template_path: Path
    ppt_output_path: Path


def _resolve_path(path_value: Optional[str], default: Path) -> Path:
    """Resolve user supplied paths with a sensible default."""
    if path_value:
        candidate = Path(path_value).expanduser()
    else:
        candidate = default

    return candidate.resolve()


def load_settings() -> Settings:
    """
    Load configuration from environment variables and `.env` file.

    Raises:
        ValueError: if any mandatory Azure configuration value is missing.
    """

    load_dotenv()

    base_dir = Path(__file__).resolve().parent.parent
    template_default = base_dir / "Design-1.pptx"
    output_default = base_dir / "output.pptx"

    azure_settings = AzureSettings(
        api_key=_require_env("AZURE_OPENAI_API_KEY"),
        endpoint=_require_env("AZURE_OPENAI_ENDPOINT"),
        api_version=_require_env("AZURE_OPENAI_VERSION"),
        chat_deployment=_require_env("AZURE_GPT41_MODEL"),
        embedding_deployment=_require_env("AZURE_OPENAI_EMBEDDINGS_MODEL"),
    )

    template_path = _resolve_path(
        os.getenv("DEEP_RESEARCHER_TEMPLATE_PATH"),
        template_default,
    )
    output_path = _resolve_path(
        os.getenv("DEEP_RESEARCHER_OUTPUT_PATH"),
        output_default,
    )

    return Settings(
        azure=azure_settings,
        ppt_template_path=template_path,
        ppt_output_path=output_path,
    )


def _require_env(name: str) -> str:
    """Fetch mandatory environment variables with a helpful error."""
    value = os.getenv(name)
    if not value:
        raise ValueError(
            f"Environment variable '{name}' is required but was not provided."
        )
    return value


__all__ = ["AzureSettings", "Settings", "load_settings"]

