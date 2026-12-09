"""Alert creation, 24-hour verified-only deduplication, and FCM dispatch."""

from datetime import datetime, timedelta, timezone
from typing import Any, Optional

from app.config import get_settings
from app.db.firestore_repo import DatabaseRepository
from app.engine.risk_engine import DiseaseRiskResult
from app.services.fcm_service import FirebaseMessagingSender, NotificationSenderInterface


def _ensure_utc(dt: datetime) -> datetime:
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def should_send_high_risk_alert(
    result: DiseaseRiskResult,
    last_alert_sent_at_by_disease: dict[str, Any],
    now: datetime,
    cooldown_hours: int,
) -> bool:
    """Allow alert ONLY when risk is HIGH, rule is verified, and 24h cooldown elapsed."""
    if result.level != "high":
        return False
    if not result.verified_rule:
        return False

    last_sent = last_alert_sent_at_by_disease.get(result.disease_id)
    if last_sent is None:
        return True

    last_dt = _ensure_utc(last_sent)
    return (now - last_dt) >= timedelta(hours=cooldown_hours)


def record_eligible_alerts(
    repo: DatabaseRepository,
    farm: dict[str, Any],
    assessment_id: str,
    results: list[DiseaseRiskResult],
    notifier: Optional[NotificationSenderInterface] = None,
) -> list[dict[str, Any]]:
    """Create Firestore alerts and send FCM push for eligible verified High-risk diseases."""
    settings = get_settings()
    now = datetime.now(timezone.utc)
    last_sent_map = dict(farm.get("lastAlertSentAtByDisease") or {})
    sender = notifier if notifier is not None else FirebaseMessagingSender()

    owner = repo.get_user(str(farm.get("ownerUid") or "")) if farm.get("ownerUid") else None
    tokens = list((owner or {}).get("fcmTokens") or [])

    created_alerts: list[dict[str, Any]] = []

    for res in results:
        if should_send_high_risk_alert(
            res,
            last_sent_map,
            now=now,
            cooldown_hours=settings.alert_cooldown_hours,
        ):
            alert = repo.create_alert(
                farm["farmId"],
                {
                    "assessmentId": assessment_id,
                    "diseaseId": res.disease_id,
                    "ruleId": res.rule_id,
                    "verifiedRule": True,
                    "score": res.score,
                    "level": "high",
                },
            )
            last_sent_map[res.disease_id] = alert.get("sentAt", now)
            pushed_count = sender.send_high_risk_push(tokens, farm, alert)
            created_alerts.append({**alert, "pushSentCount": pushed_count})
    return created_alerts
