"""Global pytest fixtures ensuring tests never read real .env or contact live services."""

import os
import pytest

from app.config import get_settings

# Ensure even module-import-time settings loads never touch real backend/.env
os.environ["CROPGUARD_IGNORE_DOTENV"] = "1"
get_settings.cache_clear()


@pytest.fixture(autouse=True)
def isolate_settings_from_real_env(monkeypatch: pytest.MonkeyPatch) -> None:
    """Override secret env vars with empty/nonexistent values for every test."""
    monkeypatch.setenv("CROPGUARD_IGNORE_DOTENV", "1")
    monkeypatch.setenv("APP_ENV", "test")
    monkeypatch.setenv("OPENWEATHER_API_KEY", "")
    monkeypatch.setenv("FIREBASE_CREDENTIALS_PATH", "./nonexistent-test-sa.json")
    monkeypatch.setenv("FIREBASE_PROJECT_ID", "test-cropguard")
    monkeypatch.delenv("FIRESTORE_EMULATOR_HOST", raising=False)
    monkeypatch.delenv("FIREBASE_AUTH_EMULATOR_HOST", raising=False)
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()
