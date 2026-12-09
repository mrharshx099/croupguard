"""Firebase initialization helper supporting both Service Account and Emulator."""

import os
from pathlib import Path
import threading
from typing import Any

import firebase_admin
from firebase_admin import credentials, firestore

from app.config import get_settings
from app.core.exceptions import MissingConfigurationError

_firebase_init_lock = threading.Lock()


def is_emulator_mode() -> bool:
    """Return True when Firebase Auth or Firestore emulator env vars are active."""
    return bool(
        os.getenv("FIRESTORE_EMULATOR_HOST") or os.getenv("FIREBASE_AUTH_EMULATOR_HOST")
    )


def is_firebase_configured() -> bool:
    """Return True when either emulator mode or a real service account JSON is available."""
    if is_emulator_mode():
        return True
    settings = get_settings()
    cred_path = Path(settings.firebase_credentials_path)
    return cred_path.is_file()


class _EmulatorAnonymousCredential(credentials.Base):
    """Anonymous credential so Firebase Admin works with local emulators without ADC."""

    def get_credential(self) -> Any:
        from google.auth.credentials import AnonymousCredentials

        return AnonymousCredentials()


def get_firebase_app() -> firebase_admin.App:
    """Return initialized Firebase Admin App, or raise MissingConfigurationError."""
    if firebase_admin._apps:  # noqa: SLF001
        return firebase_admin.get_app()

    with _firebase_init_lock:
        if firebase_admin._apps:  # noqa: SLF001
            return firebase_admin.get_app()

        settings = get_settings()
        if is_emulator_mode():
            project_id = settings.firebase_project_id or os.getenv(
                "GOOGLE_CLOUD_PROJECT", "demo-cropguard"
            )
            return firebase_admin.initialize_app(
                credential=_EmulatorAnonymousCredential(),
                options={"projectId": project_id},
            )

        cred_path = Path(settings.firebase_credentials_path)
        if not cred_path.is_file():
            raise MissingConfigurationError(
                "Firebase credentials not configured. Set FIREBASE_CREDENTIALS_PATH "
                "to your service account JSON or start the Firebase Emulator."
            )

        cred = credentials.Certificate(str(cred_path))
        options: dict[str, Any] = {}
        if settings.firebase_project_id:
            options["projectId"] = settings.firebase_project_id
        return firebase_admin.initialize_app(cred, options=options or None)


def get_firestore_client() -> Any:
    """Return Firestore client after ensuring Firebase Admin SDK is initialized."""
    app = get_firebase_app()
    return firestore.client(app=app)
