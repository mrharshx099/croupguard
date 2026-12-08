"""Risk assessment, history, and alert endpoints."""

from datetime import date, datetime, timedelta, timezone
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.auth.firebase_auth import AuthenticatedUser, get_current_user
from app.config import get_settings
from app.core.exceptions import (
    ExternalServiceError,
    MissingConfigurationError,
    WeatherCacheExpiredError,
)
from app.db.firestore_repo import DatabaseRepository
from app.dependencies import get_db_repo, get_owned_farm_or_403
from app.engine.crop_stage import compute_crop_stage, merge_pest_observations
from app.engine.risk_engine import EngineThresholds, FarmReadings, RiskFusionEngine
from app.engine.rule_loader import parse_disease_rule
from app.models.schemas import AssessRiskRequest
from app.services.alert_service import record_eligible_alerts
from app.services.weather_service import WeatherService


router = APIRouter(prefix="/farms", tags=["risk"])


def _highest_risk_level(levels: list[str]) -> str:
    priority = {"high": 3, "medium": 2, "low": 1, "insufficient_data": 0}
    if not levels:
        return "insufficient_data"
    return max(levels, key=lambda lvl: priority.get(lvl, 0))


def _serialize_param(item: Any) -> dict[str, Any]:
    """Return structured parameter keys, values, and criteria without English prose."""
    return {
        "key": item.key,
        "status": item.status,
        "actual_value": item.actual_value,
        "unit": item.unit,
        "weight": item.weight,
        "param_type": item.param_type,
        "min_value": item.min_value,
        "max_value": item.max_value,
        "favourable_values": list(item.favourable_values),
    }


def _serialize_result(result: Any, raw_rule: dict[str, Any]) -> dict[str, Any]:
    """Return keys, numeric/categorical values, level codes, and localized actions."""
    actions = raw_rule.get("preventiveActions") or []
    return {
        "rule_id": result.rule_id,
        "crop": result.crop,
        "disease_id": result.disease_id,
        "score": result.score,
        "level": result.level,
        "data_completeness_pct": result.data_completeness_pct,
        "available_weight": result.available_weight,
        "total_configured_weight": result.total_configured_weight,
        "matched_weight": result.matched_weight,
        "verified_rule": result.verified_rule,
        "source": result.source,
        "matched": [_serialize_param(p) for p in result.matched],
        "unmatched": [_serialize_param(p) for p in result.unmatched],
        "missing": [_serialize_param(p) for p in result.missing],
        "not_configured": [_serialize_param(p) for p in result.not_configured],
        "preventive_actions_localized": actions,
    }


@router.post("/{farm_id}/assess", status_code=status.HTTP_201_CREATED)
def run_risk_assessment(
    farm_id: str,
    body: AssessRiskRequest,
    user: AuthenticatedUser = Depends(get_current_user),
    repo: DatabaseRepository = Depends(get_db_repo),
) -> dict[str, Any]:
    """Combine live weather, latest sensor/manual reading, NPK, pests, stage, and rules."""
    farm = get_owned_farm_or_403(repo, farm_id, user.uid, is_admin=user.is_admin)
    settings = get_settings()

    weather_error: str | None = None
    try:
        weather = WeatherService(repo).get_weather(farm["latitude"], farm["longitude"])
        weather_status = "cached" if weather.get("cached") else "live"
    except MissingConfigurationError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(exc),
        ) from exc
    except WeatherCacheExpiredError as exc:
        # Cached weather >24h old and live refresh failed:
        # treat temp/humidity/rainfall as missing so Risk Engine excludes them.
        weather = {
            "current": {},
            "forecastSummary": {},
            "fetchedAt": None,
            "cached": False,
            "stale": False,
        }
        weather_status = "expired"
        weather_error = str(exc)
    except ExternalServiceError as exc:
        # Weather API failed and no cached weather exists:
        # leave temp/humidity/rainfall as None so Risk Engine marks them "missing".
        weather = {
            "current": {},
            "forecastSummary": {},
            "fetchedAt": None,
            "cached": False,
            "stale": False,
        }
        weather_status = "unavailable"
        weather_error = str(exc)

    latest_reading = repo.get_latest_reading(farm_id) or {}
    soil_status = "unavailable"
    soil_moisture: Any = None
    soil_ph: Any = None
    recorded_at = latest_reading.get("recordedAt")
    if latest_reading:
        if isinstance(recorded_at, datetime):
            rec_utc = (
                recorded_at.replace(tzinfo=timezone.utc)
                if recorded_at.tzinfo is None
                else recorded_at.astimezone(timezone.utc)
            )
            max_soil_age = timedelta(hours=settings.soil_max_stale_hours)
            if (datetime.now(timezone.utc) - rec_utc) > max_soil_age:
                soil_status = "expired"
            else:
                soil_status = "valid"
                soil_moisture = latest_reading.get("soilMoisturePct")
                soil_ph = latest_reading.get("soilPh")
        else:
            soil_status = "valid"
            soil_moisture = latest_reading.get("soilMoisturePct")
            soil_ph = latest_reading.get("soilPh")

    npk = farm.get("soilNpk") or {}
    sowing_str = farm.get("sowingDate")
    sowing_dt = date.fromisoformat(sowing_str) if sowing_str else None
    crop_stage = compute_crop_stage(sowing_dt)
    pests = merge_pest_observations(body.insect_reports)

    leaf_match = None
    if body.leaf_image_id:
        meta = repo.get_leaf_image_meta(farm_id, body.leaf_image_id)
        if meta is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Referenced leafImageId not found for this farm.",
            )
        analysis = meta.get("analysis") or {}
        if analysis.get("accepted"):
            leaf_match = analysis.get("predictedLabel")

    current_w = weather.get("current") or {}
    forecast_w = weather.get("forecastSummary") or {}

    # Temperature, humidity, and rainfall come ONLY from OpenWeatherMap weatherSnapshot.
    readings_map = {
        "air_temp_c": current_w.get("tempC"),
        "air_humidity_pct": current_w.get("humidityPct"),
        "rain_24h_mm": current_w.get("rain24hMm"),
        "forecast_max_humidity_pct": forecast_w.get("maxHumidityPct"),
        "forecast_rain_mm": forecast_w.get("rainMm"),
        "soil_moisture_pct": soil_moisture,
        "soil_ph": soil_ph,
        "soil_n": npk.get("n"),
        "soil_p": npk.get("p"),
        "soil_k": npk.get("k"),
        "crop_stage": crop_stage,
        "leaf_disease_match": leaf_match,
        **pests,
    }

    raw_rules = repo.list_rules(crop=farm["crop"])
    raw_by_id = {r.get("ruleId", f"{r.get('crop')}__{r.get('diseaseId')}"): r for r in raw_rules}
    disease_rules = [parse_disease_rule(r) for r in raw_rules]

    engine = RiskFusionEngine(
        EngineThresholds(
            medium_min=settings.risk_medium_min,
            high_min=settings.risk_high_min,
            min_available_weight_ratio=settings.min_available_weight_ratio,
        )
    )
    results = engine.evaluate_crop(disease_rules, FarmReadings(readings_map))

    serialized_results = [
        _serialize_result(r, raw_by_id.get(r.rule_id, {})) for r in results
    ]
    highest_level = _highest_risk_level([r.level for r in results])

    assessment_payload = {
        "crop": farm["crop"],
        "cropStage": crop_stage,
        "triggeredBy": "manual",
        "weatherSnapshot": {
            "source": "Weather API",
            "status": weather_status,
            "error": weather_error,
            "tempC": current_w.get("tempC"),
            "humidityPct": current_w.get("humidityPct"),
            "rain24hMm": current_w.get("rain24hMm"),
            "forecastMaxHumidityPct": forecast_w.get("maxHumidityPct"),
            "forecastRainMm": forecast_w.get("rainMm"),
            "fetchedAt": weather.get("fetchedAt"),
            "cached": weather.get("cached", False),
            "stale": weather.get("stale", False),
        },
        "sensorSnapshot": {
            "status": soil_status,
            "soilMoisturePct": soil_moisture,
            "soilPh": soil_ph,
            "recordedAt": recorded_at,
            "source": latest_reading.get("source"),
        },
        "npkSnapshot": npk,
        "insectReports": pests,
        "leafImageId": body.leaf_image_id,
        "results": serialized_results,
        "highestLevel": highest_level,
    }
    saved = repo.save_assessment(farm_id, assessment_payload)
    alerts = record_eligible_alerts(repo, farm, saved["assessmentId"], results)
    return {**saved, "alertsTriggered": len(alerts)}


@router.get("/{farm_id}/assessments")
def list_assessments(
    farm_id: str,
    limit: int = Query(default=20, ge=1, le=100),
    user: AuthenticatedUser = Depends(get_current_user),
    repo: DatabaseRepository = Depends(get_db_repo),
) -> list[dict[str, Any]]:
    """Fetch chronological assessment history for a farm."""
    get_owned_farm_or_403(repo, farm_id, user.uid, is_admin=user.is_admin)
    return repo.list_assessments(farm_id, limit=limit)


@router.get("/{farm_id}/alerts")
def list_alerts(
    farm_id: str,
    user: AuthenticatedUser = Depends(get_current_user),
    repo: DatabaseRepository = Depends(get_db_repo),
) -> list[dict[str, Any]]:
    """Fetch verified High-risk alerts for a farm."""
    get_owned_farm_or_403(repo, farm_id, user.uid, is_admin=user.is_admin)
    return repo.list_alerts(farm_id)


@router.patch("/{farm_id}/alerts/{alert_id}/read")
def mark_alert_read(
    farm_id: str,
    alert_id: str,
    user: AuthenticatedUser = Depends(get_current_user),
    repo: DatabaseRepository = Depends(get_db_repo),
) -> dict[str, str]:
    """Mark a farm alert as read."""
    get_owned_farm_or_403(repo, farm_id, user.uid, is_admin=user.is_admin)
    if not repo.mark_alert_read(farm_id, alert_id):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Alert not found.",
        )
    return {"status": "read"}
