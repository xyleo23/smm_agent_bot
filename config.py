"""Configuration loading from environment variables."""

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from .env file."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        env_ignore_empty=True,
        extra="ignore",
    )

    bot_token: SecretStr = Field(..., validation_alias="BOT_TOKEN")
    openrouter_api_key: SecretStr = Field(..., validation_alias="OPENROUTER_API_KEY")

    def get_bot_token(self) -> str:
        """Return bot token as plain string for aiogram."""
        return self.bot_token.get_secret_value()

    def get_openrouter_api_key(self) -> str:
        """Return OpenRouter API key as plain string."""
        return self.openrouter_api_key.get_secret_value()


settings = Settings()
