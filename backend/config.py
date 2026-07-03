"""
Corenexus AI — Application Configuration

Central configuration management using pydantic-settings.
Loads from environment variables and .env file.
"""

import os
from typing import List, Optional
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
    )

    # --- Application ---
    app_env: str = "development"
    app_port: int = 8000
    cors_origins: str = "http://localhost:5173,http://localhost:3000"
    secret_key: str = "change-this-to-a-random-secret-string"

    # --- Google Gemini ---
    gemini_api_key: str = ""
    gemini_model: str = "gemini-1.5-flash"
    gemini_max_tokens: int = 8192
    gemini_temperature: float = 0.7

    # --- Supabase ---
    supabase_url: Optional[str] = None
    supabase_anon_key: Optional[str] = None
    supabase_service_key: Optional[str] = None

    # --- Integrations ---
    slack_webhook_url: Optional[str] = None
    notion_api_key: Optional[str] = None
    notion_database_id: Optional[str] = None
    resend_api_key: Optional[str] = None

    @property
    def cors_origin_list(self) -> List[str]:
        """Parse CORS origins into a list."""
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    @property
    def is_production(self) -> bool:
        return self.app_env == "production"

    def validate_gemini_key(self) -> bool:
        """Check if Gemini API key is configured."""
        return bool(self.gemini_api_key and self.gemini_api_key != "your_gemini_api_key_here")

    def validate_supabase(self) -> bool:
        """Check if Supabase is configured."""
        return bool(
            self.supabase_url
            and self.supabase_anon_key
            and self.supabase_url != "your_supabase_project_url"
        )


# Singleton instance
settings = Settings()
