from functools import lru_cache

from dotenv import load_dotenv
from pydantic_settings import BaseSettings, SettingsConfigDict


load_dotenv()


class Settings(BaseSettings):
    """Centralized environment configuration for tokens and runtime settings."""

    github_token: str
    anthropic_api_key: str
    github_webhook_secret: str
    max_diff_chars: int = 60000

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


@lru_cache
def get_settings() -> Settings:
    """Cache settings so every module reads the same validated environment values."""
    return Settings()


settings = get_settings()
