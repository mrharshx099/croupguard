"""Application configuration loaded from environment variables."""

import os
from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Runtime settings for CropGuard backend.

    All secrets are supplied via environment variables or a local `.env` file
    (never committed to Git).
    """

    app_env: str = "development"
    host: str = "0.0.0.0"
    port: int = 8000
    cors_allowed_origins: str = (
        "https://cropguard-6f5d3.web.app,"
        "https://cropguard-6f5d3.firebaseapp.com,"
        "https://cropguard-6f5d3-admin.web.app,"
        "https://cropguard-6f5d3-admin.firebaseapp.com"
    )

    # Firebase Admin SDK
    firebase_credentials_path: str = "./secrets/firebase-adminsdk.json"
    firebase_project_id: str = ""

    # OpenWeatherMap & freshness limits
    openweather_api_key: str = ""
    weather_cache_ttl_minutes: int = 30
    weather_max_stale_hours: int = 24
    soil_max_stale_hours: int = 24
    soil_ph_max_stale_days: int = 30

    # Pluggable Leaf Image Storage (no Firebase Storage)
    image_storage_backend: str = "local"
    local_image_storage_dir: str = "./storage/leaf_images"
    max_leaf_image_bytes: int = 5 * 1024 * 1024  # 5 MB
    leaf_model_dir: str = ""  # Optional override; defaults to backend/models/leaf/

    # Risk Fusion Engine thresholds (0-100, compared against unrounded score)
    risk_medium_min: float = 40.0
    risk_high_min: float = 70.0
    min_available_weight_ratio: float = 0.5

    # Alerts & scheduling
    alert_cooldown_hours: int = 24
    scheduler_interval_minutes: int = 60

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


@lru_cache
def get_settings() -> Settings:
    """Return cached application settings (skips .env when CROPGUARD_IGNORE_DOTENV=1)."""
    if os.getenv("CROPGUARD_IGNORE_DOTENV") == "1":
        return Settings(_env_file=None)
    return Settings()
