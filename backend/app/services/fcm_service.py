"""Firebase Cloud Messaging (FCM) notification dispatch behind an interface."""

from abc import ABC, abstractmethod
import logging
from typing import Any, Sequence

from firebase_admin import messaging

from app.core.exceptions import MissingConfigurationError
from app.db.firebase_app import get_firebase_app

logger = logging.getLogger(__name__)


class NotificationSenderInterface(ABC):
    """Pluggable push notification interface (swappable in tests)."""

    @abstractmethod
    def send_high_risk_push(
        self,
        tokens: Sequence[str],
        farm: dict[str, Any],
        alert: dict[str, Any],
    ) -> int:
        """Send a push notification to `tokens`; return count of accepted messages."""


class FirebaseMessagingSender(NotificationSenderInterface):
    """Real FCM delivery using firebase_admin.messaging."""

    def send_high_risk_push(
        self,
        tokens: Sequence[str],
        farm: dict[str, Any],
        alert: dict[str, Any],
    ) -> int:
        clean_tokens = [t.strip() for t in tokens if isinstance(t, str) and t.strip()]
        if not clean_tokens:
            return 0

        try:
            app = get_firebase_app()
        except MissingConfigurationError:
            logger.warning("Skipping FCM push: Firebase app is not configured.")
            return 0

        farm_name = str(farm.get("name") or "Farm")
        disease_id = str(alert.get("diseaseId") or "disease")
        score = alert.get("score")
        score_text = f"{score:.0f}/100" if isinstance(score, (int, float)) else "High"

        message = messaging.MulticastMessage(
            tokens=clean_tokens,
            notification=messaging.Notification(
                title=f"CropGuard Alert: {farm_name}",
                body=f"High risk for {disease_id.replace('_', ' ')} ({score_text}).",
            ),
            data={
                "farmId": str(farm.get("farmId") or ""),
                "diseaseId": disease_id,
                "assessmentId": str(alert.get("assessmentId") or ""),
                "alertId": str(alert.get("alertId") or ""),
                "verifiedRule": "true",
            },
        )
        try:
            response = messaging.send_each_for_multicast(message, app=app)
            return int(response.success_count)
        except Exception as exc:
            logger.warning("FCM multicast send failed (%s).", type(exc).__name__)
            return 0
