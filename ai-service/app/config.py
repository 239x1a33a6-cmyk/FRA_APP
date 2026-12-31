"""All settings come from environment variables (or .env in local development)."""

from functools import lru_cache
from pathlib import Path

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

ENV_FILE = Path(__file__).resolve().parent.parent / ".env"


class Settings(BaseSettings):
    # hide_input_in_errors keeps secret values out of validation error logs.
    model_config = SettingsConfigDict(
        env_file=ENV_FILE, extra="ignore", hide_input_in_errors=True
    )

    # SecretStr prints as '**********', so secrets do not leak into logs.
    database_url: SecretStr = Field(min_length=1)
    ai_service_key: SecretStr = Field(min_length=32)
    anthropic_api_key: SecretStr = SecretStr("")
    claude_model: str = "claude-haiku-5-5"


@lru_cache
def get_settings() -> Settings:
    """Read the settings once and reuse them."""
    return Settings()
