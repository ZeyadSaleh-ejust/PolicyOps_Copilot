"""Application settings, read once from the project's .env file.

Environment variables override values in .env (useful for switching provider per run).
"""

from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

# src/policyops_copilot/config.py -> project root is two levels above the package.
PROJECT_ROOT = Path(__file__).resolve().parents[2]
POLICIES_DIR = PROJECT_ROOT / "data" / "policies"
RECORDS_DIR = PROJECT_ROOT / "data" / "records"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=PROJECT_ROOT / ".env",  # absolute: works from any working directory
        env_file_encoding="utf-8",
        extra="ignore",  # unrelated keys in .env do not crash startup
    )

    MODEL_PROVIDER: Literal["ollama", "cohere"] = "cohere"
    TEMPERATURE: float = 0.0  # low randomness: more repeatable tool calls and answers

    OLLAMA_MODEL_HOST: str = "http://localhost:11434"
    OLLAMA_MODEL_ID: str = "qwen2.5:7b"

    COHERE_API_KEY: SecretStr | None = None  # SecretStr: never printed in logs or errors
    COHERE_MODEL_ID: str = "command-a-03-2025"


@lru_cache
def get_settings() -> Settings:
    """Return the settings, loading .env only on the first call."""
    return Settings()
