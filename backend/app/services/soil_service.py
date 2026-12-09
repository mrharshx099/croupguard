"""Helpers for resolving independent soil moisture and soil pH freshness."""

from datetime import datetime, timedelta, timezone
from typing import Any, Optional

from app.db.firestore_repo import DatabaseRepository


def to_utc_datetime(value: Any) -> Optional[datetime]:
    """Normalize a datetime or ISO-8601 string to timezone-aware UTC."""
    if isinstance(value, datetime):
        return (
            value.replace(tzinfo=timezone.utc)
            if value.tzinfo is None
            else value.astimezone(timezone.utc)
        )
    if isinstance(value, str):
        try:
            parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
            return (
                parsed.replace(tzinfo=timezone.utc)
                if parsed.tzinfo is None
                else parsed.astimezone(timezone.utc)
            )
        except ValueError:
            return None
    return None


def _build_metric_snapshot(
    candidate: Optional[dict[str, Any]],
    field_key: str,
    max_age: timedelta,
    now_utc: datetime,
) -> dict[str, Any]:
    """Compute validity, age, and value for a single soil metric (moisture or pH)."""
    if candidate is None:
        return {
            "value": None,
            "source": None,
            "recordedAt": None,
            "ageMinutes": None,
            "status": "unavailable",
            "expired": False,
        }

    recorded_at = to_utc_datetime(candidate.get("recordedAt"))
    if recorded_at is None:
        return {
            "value": candidate.get(field_key),
            "source": candidate.get("source"),
            "recordedAt": None,
            "ageMinutes": None,
            "status": "valid",
            "expired": False,
        }

    age = now_utc - recorded_at
    age_minutes = round(max(0.0, age.total_seconds() / 60.0), 1)
    is_expired = age > max_age
    return {
        "value": None if is_expired else candidate.get(field_key),
        "source": candidate.get("source"),
        "recordedAt": recorded_at,
        "ageMinutes": age_minutes,
        "status": "expired" if is_expired else "valid",
        "expired": is_expired,
    }


def resolve_latest_soil_state(
    repo: DatabaseRepository,
    farm_id: str,
    moisture_max_hours: int,
    ph_max_days: int,
    allow_esp32: bool = True,
    now: Optional[datetime] = None,
) -> dict[str, Any]:
    """Merge the latest soil moisture (<=24h) and latest soil pH (<=30d) independently.

    When `allow_esp32` is False (no device is currently paired to the farm),
    any orphaned `esp32` readings are ignored so moisture uses only `manual` or
    `simulated` readings.
    """
    now_utc = now or datetime.now(timezone.utc)
    recent = repo.list_recent_readings(farm_id, limit=200)
    if not allow_esp32:
        recent = [r for r in recent if r.get("source") != "esp32"]
    epoch = datetime.min.replace(tzinfo=timezone.utc)
    ordered = sorted(
        recent,
        key=lambda r: to_utc_datetime(r.get("recordedAt")) or epoch,
        reverse=True,
    )

    latest_moisture_doc: Optional[dict[str, Any]] = None
    latest_ph_doc: Optional[dict[str, Any]] = None
    for item in ordered:
        if latest_moisture_doc is None and item.get("soilMoisturePct") is not None:
            latest_moisture_doc = item
        if latest_ph_doc is None and item.get("soilPh") is not None:
            latest_ph_doc = item
        if latest_moisture_doc is not None and latest_ph_doc is not None:
            break

    moisture = _build_metric_snapshot(
        latest_moisture_doc,
        "soilMoisturePct",
        timedelta(hours=moisture_max_hours),
        now_utc,
    )
    ph = _build_metric_snapshot(
        latest_ph_doc,
        "soilPh",
        timedelta(days=ph_max_days),
        now_utc,
    )

    if moisture["status"] == "valid" or ph["status"] == "valid":
        combined_status = "valid"
    elif moisture["status"] == "expired" or ph["status"] == "expired":
        combined_status = "expired"
    else:
        combined_status = "unavailable"

    latest_doc = ordered[0] if ordered else None
    latest_age_minutes = None
    if latest_doc is not None:
        latest_dt = to_utc_datetime(latest_doc.get("recordedAt"))
        if latest_dt is not None:
            latest_age_minutes = round(
                max(0.0, (now_utc - latest_dt).total_seconds() / 60.0), 1
            )

    return {
        "moisture": moisture,
        "ph": ph,
        "combinedStatus": combined_status,
        "latestReading": latest_doc,
        "latestAgeMinutes": latest_age_minutes,
    }
