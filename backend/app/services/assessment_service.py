"""Shared risk assessment execution for manual requests and scheduled background runs."""

from datetime import date
import logging
from typing import Any, Literal, Mapping, Optional

from fastapi import HTTPException, status

from app.config import get_settings
from app.core.exceptions import (
    ExternalServiceError,
    MissingConfigurationError,
    WeatherCacheExpiredError,
)
from app.db.firestore_repo import DatabaseRepository
from app.engine.crop_stage import compute_crop_stage, merge_pest_observations
from app.engine.risk_engine import EngineThresholds, FarmReadings, RiskFusionEngine
from app.engine.rule_loader import parse_disease_rule
from app.services.alert_service import record_eligible_alerts
from app.services.fcm_service import NotificationSenderInterface
from app.services.soil_service import resolve_latest_soil_state
from app.services.weather_service import WeatherService

logger = logging.getLogger(__name__)


def highest_risk_level(levels: list[str]) -> str:
    priority = {"high": 3, "medium": 2, "low": 1, "insufficient_data": 0}
    if not levels:
        return "insufficient_data"
    return max(levels, key=lambda lvl: priority.get(lvl, 0))


def serialize_param(item: Any) -> dict[str, Any]:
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


def serialize_result(result: Any, raw_rule: dict[str, Any]) -> dict[str, Any]:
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
        "matched": [serialize_param(p) for p in result.matched],
        "unmatched": [serialize_param(p) for p in result.unmatched],
        "missing": [serialize_param(p) for p in result.missing],
        "not_configured": [serialize_param(p) for p in result.not_configured],
        "preventive_actions_localized": actions,
    }


def evaluate_and_save_farm_assessment(
    repo: DatabaseRepository,
    farm: dict[str, Any],
    insect_reports: Optional[Mapping[str, str]] = None,
    leaf_image_id: Optional[str] = None,
    triggered_by: Literal["manual", "scheduled"] = "manual",
    notifier: Optional[NotificationSenderInterface] = None,
) -> dict[str, Any]:
    """Run full risk pipeline for a farm, save assessment, and dispatch verified High alerts."""
    farm_id = farm["farmId"]
    settings = get_settings()

    weather_error: str | None = None
    try:
        weather = WeatherService(repo).get_weather(farm["latitude"], farm["longitude"])
        weather_status = "cached" if weather.get("cached") else "live"
    except WeatherCacheExpiredError as exc:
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
        weather = {
            "current": {},
            "forecastSummary": {},
            "fetchedAt": None,
            "cached": False,
            "stale": False,
        }
        weather_status = "unavailable"
        weather_error = str(exc)

    soil_state = resolve_latest_soil_state(
        repo,
        farm_id,
        moisture_max_hours=settings.soil_max_stale_hours,
        ph_max_days=settings.soil_ph_max_stale_days,
        allow_esp32=bool(farm.get("pairedDeviceId")),
    )
    moisture_snap = soil_state["moisture"]
    ph_snap = soil_state["ph"]
    soil_status = soil_state["combinedStatus"]
    soil_moisture = moisture_snap["value"]
    soil_ph = ph_snap["value"]
    recorded_at = moisture_snap["recordedAt"] or ph_snap["recordedAt"]
    soil_source = moisture_snap["source"] or ph_snap["source"]

    npk = farm.get("soilNpk") or {}
    sowing_str = farm.get("sowingDate")
    sowing_dt = date.fromisoformat(sowing_str) if sowing_str else None
    crop_stage = compute_crop_stage(sowing_dt)
    pests = merge_pest_observations(dict(insect_reports or {}))

    leaf_match = None
    if leaf_image_id:
        meta = repo.get_leaf_image_meta(farm_id, leaf_image_id)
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
    raw_by_id = {
        r.get("ruleId", f"{r.get('crop')}__{r.get('diseaseId')}"): r for r in raw_rules
    }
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
        serialize_result(r, raw_by_id.get(r.rule_id, {})) for r in results
    ]
    highest_level = highest_risk_level([r.level for r in results])

    assessment_payload = {
        "crop": farm["crop"],
        "cropStage": crop_stage,
        "triggeredBy": triggered_by,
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
            "source": soil_source,
            "moisture": moisture_snap,
            "ph": ph_snap,
        },
        "npkSnapshot": npk,
        "insectReports": pests,
        "leafImageId": leaf_image_id,
        "results": serialized_results,
        "highestLevel": highest_level,
    }
    saved = repo.save_assessment(farm_id, assessment_payload)
    alerts = record_eligible_alerts(
        repo,
        farm,
        saved["assessmentId"],
        results,
        notifier=notifier,
    )
    push_sent_total = sum(int(a.get("pushSentCount", 0)) for a in alerts)
    return {
        **saved,
        "alertsTriggered": len(alerts),
        "pushesSent": push_sent_total,
    }


def run_scheduled_risk_checks(
    repo: DatabaseRepository,
    notifier: Optional[NotificationSenderInterface] = None,
) -> dict[str, int]:
    """Run scheduled risk checks for every active farm without stopping on one failure."""
    farms = repo.list_all_farms()
    summary = {
        "farmsChecked": 0,
        "skippedInactive": 0,
        "assessmentsSaved": 0,
        "alertsTriggered": 0,
        "pushesSent": 0,
        "errors": 0,
    }

    for farm in farms:
        if farm.get("active", True) is False:
            summary["skippedInactive"] += 1
            continue
        summary["farmsChecked"] += 1
        try:
            outcome = evaluate_and_save_farm_assessment(
                repo,
                farm,
                insect_reports={},
                leaf_image_id=None,
                triggered_by="scheduled",
                notifier=notifier,
            )
            summary["assessmentsSaved"] += 1
            summary["alertsTriggered"] += int(outcome.get("alertsTriggered", 0))
            summary["pushesSent"] += int(outcome.get("pushesSent", 0))
        except MissingConfigurationError as exc:
            summary["errors"] += 1
            logger.warning("Scheduled check skipped farm: %s", exc)
        except Exception as exc:
            summary["errors"] += 1
            logger.warning("Scheduled check failed for farm (%s).", type(exc).__name__)

    return summary
