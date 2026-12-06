"""Environment-based application configuration."""

from __future__ import annotations

from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Central configuration loaded from environment variables or .env."""

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    APP_NAME: str = "VIGIL – AI Voice Agent Safety & Invariant Verification Platform"
    APP_VERSION: str = "2.0.0"
    ENVIRONMENT: str = "development"
    LOG_LEVEL: str = "INFO"

    DATABASE_URL: str = "sqlite:///./vigil_voice.db"
    CORS_ORIGINS: str = "http://localhost:5173,http://127.0.0.1:5173,http://localhost:3000"

    # Configurable policy defaults
    QUIET_HOURS_START: int = 8
    QUIET_HOURS_END: int = 21
    TARGET_DAILY_CALLS: int = 100_000
    MAX_APR_PCT: float = 36.0
    MIN_APR_PCT: float = 8.0
    MAX_WAIVER_AMOUNT: float = 5000.0

    # Directories relative to repo root
    DATASETS_DIR: str = str(Path(__file__).resolve().parents[3] / "datasets")
    REPORTS_DIR: str = str(Path(__file__).resolve().parents[3] / "reports")

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.CORS_ORIGINS.split(",") if o.strip()]


settings = Settings()
