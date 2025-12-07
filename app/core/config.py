"""
Core configuration settings for the FastAPI application.

This module handles all environment-based configuration using Pydantic BaseSettings.
"""

from typing import Any

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",
    )

    # Application
    PROJECT_NAME: str = "FastAPI Template"
    VERSION: str = "1.0.0"
    DESCRIPTION: str = "A simple FastAPI template"
    DEBUG: bool = False
    ENVIRONMENT: str = "development"
    PORT: int = 8000

    # Database
    DATABASE_URL: str | None = ""

    # CORS
    ALLOWED_HOSTS: list[str] = ["*"]
    ALLOW_ORIGINS: list[str] = ["*"]
    ALLOW_CREDENTIALS: bool = True
    ALLOW_METHODS: list[str] = ["*"]
    ALLOW_HEADERS: list[str] = ["*"]

    # API Settings
    API_V1_STR: str = "/api/v1"

    # Logging
    LOG_LEVEL: str = "INFO"
    LOG_FORMAT: str = "%(levelname)s: %(asctime)s - %(name)s - %(message)s"

    # ==========================================================================
    # A2A Protocol Settings
    # ==========================================================================
    A2A_PROTOCOL_VERSION: str = "1.0"
    A2A_AGENT_NAME: str = "FastAPI A2A Agent"
    A2A_AGENT_DESCRIPTION: str = "An A2A-compliant AI agent built with FastAPI"
    A2A_AGENT_VERSION: str = "1.0.0"

    # A2A Capabilities
    A2A_STREAMING_ENABLED: bool = True
    A2A_EXTENDED_CARD_ENABLED: bool = False

    # A2A Input/Output Modes
    A2A_DEFAULT_INPUT_MODES: list[str] = ["text/plain", "application/json"]
    A2A_DEFAULT_OUTPUT_MODES: list[str] = ["text/plain", "application/json"]

    # A2A Skills Configuration (list of skill dictionaries)
    # Each skill: {"id": str, "name": str, "description": str, "tags": [str], "examples": [str]}
    A2A_SKILLS: list[dict[str, Any]] = Field(default_factory=list)

    # A2A Provider Information
    A2A_PROVIDER_NAME: str | None = None
    A2A_PROVIDER_URL: str | None = None

    # A2A Branding
    A2A_ICON_URL: str | None = None
    A2A_DOCUMENTATION_URL: str | None = None

    # ==========================================================================
    # Security Settings
    # ==========================================================================
    A2A_SECURITY_ENABLED: bool = True
    A2A_BEARER_TOKEN: str | None = None  # Set via environment variable
    A2A_JWT_SECRET: str | None = None  # For JWT validation
    A2A_JWT_ALGORITHM: str = "HS256"


# Global settings instance
settings = Settings()


def get_settings() -> Settings:
    """Get application settings instance."""
    return settings


# Environment-specific configurations
def is_development() -> bool:
    """Check if running in development environment."""
    return settings.ENVIRONMENT.lower() in ("development", "dev", "local")


def is_production() -> bool:
    """Check if running in production environment."""
    return settings.ENVIRONMENT.lower() in ("production", "prod")
