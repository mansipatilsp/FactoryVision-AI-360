"""Application configuration using Pydantic Settings.

Loads values from environment variables and an optional `.env` file located
at either `backend/.env` or the repository root `.env`.
"""

from functools import lru_cache
from pathlib import Path
from typing import List

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parents[2]
PROJECT_ROOT = BACKEND_DIR.parent


class Settings(BaseSettings):
    """Centralized, validated runtime settings."""

    model_config = SettingsConfigDict(
        env_file=(PROJECT_ROOT / ".env", BACKEND_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    app_name: str = "FactoryVision AI 360"
    app_version: str = "1.0.0-phase7"
    current_phase: int = 7
    environment: str = "development"
    debug: bool = True
    log_level: str = "INFO"

    backend_host: str = "127.0.0.1"
    backend_port: int = 8000
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"

    # Security / JWT (set SECRET_KEY in .env for persistent tokens across restarts)
    secret_key: str = ""
    access_token_expire_minutes: int = 60

    # Database: Set PostgreSQL URL in .env (`postgresql+psycopg://...`).
    # Defaults to local SQLite file for zero-Docker 8 GB Mac dev & fast pytest runs.
    database_url: str = f"sqlite:///{(BACKEND_DIR / 'storage' / 'factoryvision.db').as_posix()}"

    # Hardware optimization profile (tuned for MacBook Air M4 8 GB RAM)
    low_ram_mode: bool = True
    max_image_size: int = 640
    device_preference: str = "auto"

    @field_validator("max_image_size")
    @classmethod
    def validate_image_size(cls, value: int) -> int:
        if value < 128 or value > 2048:
            raise ValueError("max_image_size must be between 128 and 2048")
        return value

    @property
    def cors_origin_list(self) -> List[str]:
        """Parse comma-separated CORS origins cleanly."""
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    @property
    def project_root(self) -> Path:
        return PROJECT_ROOT

    @property
    def datasets_dir(self) -> Path:
        return PROJECT_ROOT / "datasets"

    @property
    def models_dir(self) -> Path:
        return PROJECT_ROOT / "models"


@lru_cache
def get_settings() -> Settings:
    """Return a cached Settings instance."""
    return Settings()
