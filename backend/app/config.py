"""Application configuration loaded from environment variables / .env file."""
from __future__ import annotations

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Central, typed configuration for the backend."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # --- Groq LLM ---
    groq_api_key: str = ""
    groq_model: str = "llama-3.1-8b-instant"
    groq_model_large: str = "llama-3.3-70b-versatile"

    # --- Database ---
    # Empty => fall back to a local SQLite file so the project runs out of the box.
    database_url: str = ""

    # --- CORS ---
    frontend_origin: str = "http://localhost:5173"

    @property
    def resolved_database_url(self) -> str:
        """Return a usable SQLAlchemy URL, defaulting to SQLite when unset."""
        if self.database_url and self.database_url.strip():
            return self.database_url.strip()
        return "sqlite:///./crm.db"

    @property
    def llm_enabled(self) -> bool:
        """True only when a Groq key is configured."""
        return bool(self.groq_api_key and self.groq_api_key.strip()
                    and not self.groq_api_key.startswith("gsk_your_"))


@lru_cache
def get_settings() -> Settings:
    """Cached singleton accessor for application settings."""
    return Settings()
