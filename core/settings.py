"""Settings configuration using pydantic-settings."""
from pathlib import Path
from typing import Optional

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Settings for Azure OpenAI API configuration."""

    model_config = SettingsConfigDict(
        env_file=str(Path(__file__).parent.parent / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    # Azure OpenAI settings
    azure_openai_api_key: str
    azure_openai_endpoint: str
    azure_openai_api_version: str = "2024-02-15-preview"
    azure_openai_deployment_name: Optional[str] = None

    # Optional settings
    azure_openai_organization: Optional[str] = None
    azure_openai_timeout: int = 60
    azure_openai_max_retries: int = 3

    # WhatsApp settings (optional until properly configured)
    whatsapp_api_instance_id: Optional[str] = None
    whatsapp_api_token: Optional[str] = None

