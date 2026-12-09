"""OpenWeatherMap weather service with Firestore caching and strict key checks."""

from datetime import datetime, timedelta, timezone
import logging
import math
from typing import Any, Optional

import httpx

from app.config import get_settings
from app.core.exceptions import (
    ExternalServiceError,
    MissingConfigurationError,
    WeatherCacheExpiredError,
    sanitize_error_message,
)
from app.db.firestore_repo import DatabaseRepository


OWM_CURRENT_URL = "https://api.openweathermap.org/data/2.5/weather"
OWM_FORECAST_URL = "https://api.openweathermap.org/data/2.5/forecast"
OPEN_METEO_FORECAST_URL = "https://api.open-meteo.com/v1/forecast"
OPEN_METEO_TIMEOUT_SECONDS = 5.0

logger = logging.getLogger(__name__)


def _parse_utc_hour(raw_time: Any) -> Optional[datetime]:
    if not isinstance(raw_time, str) or not raw_time.strip():
        return None
    try:
        parsed = datetime.fromisoformat(raw_time.strip().replace("Z", "+00:00"))
    except ValueError:
        return None
    return _ensure_utc(parsed)


def compute_trailing_24h_rain(
    payload: Any,
    now: Optional[datetime] = None,
) -> Optional[float]:
    """Sum the trailing 24 hourly Open-Meteo rain entries ending at the current UTC hour.

    Excludes any future hours (> current UTC hour), rejects stale fixed-date blocks,
    gaps, < 24 eligible hours, or null/invalid entries by returning None.
    """
    if not isinstance(payload, dict):
        return None
    hourly = payload.get("hourly")
    if not isinstance(hourly, dict):
        return None
    times = hourly.get("time")
    rain_series = hourly.get("rain")
    if (
        not isinstance(times, list)
        or not isinstance(rain_series, list)
        or len(times) != len(rain_series)
        or len(rain_series) < 24
    ):
        return None

    ref_now = _ensure_utc(now) if now is not None else datetime.now(timezone.utc)
    current_hour = ref_now.replace(minute=0, second=0, microsecond=0)

    by_hour: dict[datetime, Any] = {}
    for raw_t, val in zip(times, rain_series):
        ts = _parse_utc_hour(raw_t)
        if ts is None:
            return None
        if ts <= current_hour:
            by_hour[ts] = val

    eligible = sorted(by_hour.items(), key=lambda pair: pair[0])
    if len(eligible) < 24:
        return None

    trailing = eligible[-24:]
    latest_ts = trailing[-1][0]
    # Must end at current UTC hour or immediately preceding completed hour
    if latest_ts < current_hour - timedelta(hours=1) or latest_ts > current_hour:
        return None
    for idx in range(1, len(trailing)):
        if (trailing[idx][0] - trailing[idx - 1][0]) != timedelta(hours=1):
            return None

    total = 0.0
    for _, item in trailing:
        if item is None or isinstance(item, bool):
            return None
        try:
            value = float(item)
        except (TypeError, ValueError):
            return None
        if not math.isfinite(value) or value < 0.0:
            return None
        total += value
    return round(total, 2)


def _ensure_utc(dt: datetime) -> datetime:
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def _grid_key(lat: float, lon: float) -> str:
    return f"{lat:.2f}_{lon:.2f}"


class WeatherService:
    """Fetches current + 48h forecast from OpenWeatherMap and caches in Firestore."""

    def __init__(
        self,
        repo: DatabaseRepository,
        http_client: Optional[httpx.Client] = None,
    ) -> None:
        self._repo = repo
        self._http_client = http_client

    def get_weather(self, lat: float, lon: float) -> dict[str, Any]:
        """Return cached or fresh weather for coordinates.

        Raises MissingConfigurationError if OPENWEATHER_API_KEY is unset and no
        valid cache exists (never fabricates fake weather data).
        """
        settings = get_settings()
        now = datetime.now(timezone.utc)
        key = _grid_key(lat, lon)
        cached = self._repo.get_weather_cache(key)

        max_stale = timedelta(hours=settings.weather_max_stale_hours)
        cache_age: Optional[timedelta] = None
        if cached and cached.get("fetchedAt"):
            cache_age = now - _ensure_utc(cached["fetchedAt"])

        if (
            cached
            and cached.get("expiresAt")
            and _ensure_utc(cached["expiresAt"]) > now
            and (cache_age is None or cache_age <= max_stale)
        ):
            return {
                **cached,
                "cached": True,
                "stale": False,
            }

        api_key = settings.openweather_api_key.strip()
        if not api_key:
            raise MissingConfigurationError(
                "OpenWeatherMap API key is missing. Set OPENWEATHER_API_KEY in .env."
            )

        try:
            current_raw, forecast_raw = self._fetch_from_owm(lat, lon, api_key)
        except httpx.HTTPStatusError as exc:
            safe_reason = f"Weather API returned HTTP {exc.response.status_code}."
            if cached and cache_age is not None and cache_age > max_stale:
                raise WeatherCacheExpiredError(
                    f"Cached weather is older than {settings.weather_max_stale_hours} hours "
                    f"and live refresh failed ({safe_reason})."
                ) from None
            if cached:
                return {
                    **cached,
                    "cached": True,
                    "stale": True,
                }
            raise ExternalServiceError(
                f"Failed to fetch weather ({safe_reason})."
            ) from None
        except httpx.TimeoutException:
            safe_reason = "Weather API request timed out."
            if cached and cache_age is not None and cache_age > max_stale:
                raise WeatherCacheExpiredError(
                    f"Cached weather is older than {settings.weather_max_stale_hours} hours "
                    f"and live refresh failed ({safe_reason})."
                ) from None
            if cached:
                return {
                    **cached,
                    "cached": True,
                    "stale": True,
                }
            raise ExternalServiceError(
                f"Failed to fetch weather ({safe_reason})."
            ) from None
        except Exception as exc:
            safe_reason = sanitize_error_message(type(exc).__name__)
            if cached and cache_age is not None and cache_age > max_stale:
                raise WeatherCacheExpiredError(
                    f"Cached weather is older than {settings.weather_max_stale_hours} hours "
                    f"and live refresh failed ({safe_reason})."
                ) from None
            if cached:
                return {
                    **cached,
                    "cached": True,
                    "stale": True,
                }
            raise ExternalServiceError(
                f"Failed to fetch weather ({safe_reason})."
            ) from None

        rain_24h_mm = self._fetch_past_24h_rain(lat, lon, now=now)
        payload = self._normalize_weather(
            lat, lon, current_raw, forecast_raw, now, rain_24h_mm=rain_24h_mm
        )
        ttl = timedelta(minutes=settings.weather_cache_ttl_minutes)
        cache_doc = {
            **payload,
            "fetchedAt": now,
            "expiresAt": now + ttl,
        }
        self._repo.save_weather_cache(key, cache_doc)
        return {
            **cache_doc,
            "cached": False,
            "stale": False,
        }

    def _fetch_from_owm(
        self, lat: float, lon: float, api_key: str
    ) -> tuple[dict[str, Any], dict[str, Any]]:
        params = {"lat": lat, "lon": lon, "appid": api_key, "units": "metric"}
        if self._http_client is not None:
            curr_resp = self._http_client.get(OWM_CURRENT_URL, params=params, timeout=10.0)
            curr_resp.raise_for_status()
            fc_resp = self._http_client.get(OWM_FORECAST_URL, params=params, timeout=10.0)
            fc_resp.raise_for_status()
            return curr_resp.json(), fc_resp.json()

        with httpx.Client(timeout=10.0) as client:
            curr_resp = client.get(OWM_CURRENT_URL, params=params)
            curr_resp.raise_for_status()
            fc_resp = client.get(OWM_FORECAST_URL, params=params)
            fc_resp.raise_for_status()
            return curr_resp.json(), fc_resp.json()

    def _fetch_past_24h_rain(
        self, lat: float, lon: float, now: Optional[datetime] = None
    ) -> Optional[float]:
        """Fetch past-24h hourly rain (mm) ending at current UTC hour from Open-Meteo."""
        params = {
            "latitude": lat,
            "longitude": lon,
            "hourly": "rain",
            "past_days": 1,
            "forecast_days": 1,
            "timezone": "UTC",
        }
        try:
            if self._http_client is not None:
                resp = self._http_client.get(
                    OPEN_METEO_FORECAST_URL,
                    params=params,
                    timeout=OPEN_METEO_TIMEOUT_SECONDS,
                )
                resp.raise_for_status()
                payload = resp.json()
            else:
                with httpx.Client(timeout=OPEN_METEO_TIMEOUT_SECONDS) as client:
                    resp = client.get(OPEN_METEO_FORECAST_URL, params=params)
                    resp.raise_for_status()
                    payload = resp.json()
        except httpx.HTTPStatusError as exc:
            logger.warning(
                "Open-Meteo past-24h rain lookup failed (HTTP %s).",
                exc.response.status_code,
            )
            return None
        except httpx.TimeoutException:
            logger.warning("Open-Meteo past-24h rain lookup timed out.")
            return None
        except Exception as exc:
            safe_name = sanitize_error_message(type(exc).__name__)
            logger.warning("Open-Meteo past-24h rain lookup failed (%s).", safe_name)
            return None

        return compute_trailing_24h_rain(payload, now=now)

    @staticmethod
    def _normalize_weather(
        lat: float,
        lon: float,
        current_raw: dict[str, Any],
        forecast_raw: dict[str, Any],
        fetched_at: datetime,
        rain_24h_mm: Optional[float] = None,
    ) -> dict[str, Any]:
        main = current_raw.get("main") or {}
        weather_list = current_raw.get("weather") or [{}]

        current = {
            "tempC": main.get("temp"),
            "humidityPct": main.get("humidity"),
            "rain24hMm": rain_24h_mm,
            "description": weather_list[0].get("description", ""),
        }

        # OpenWeatherMap 3-hour forecast: next 16 slots = 48 hours
        slots = (forecast_raw.get("list") or [])[:16]
        temps = [s["main"]["temp"] for s in slots if s.get("main", {}).get("temp") is not None]
        hums = [s["main"]["humidity"] for s in slots if s.get("main", {}).get("humidity") is not None]
        fc_rain = sum(float((s.get("rain") or {}).get("3h") or 0.0) for s in slots)

        forecast_summary = {
            "minTempC": min(temps) if temps else None,
            "maxTempC": max(temps) if temps else None,
            "maxHumidityPct": max(hums) if hums else None,
            "rainMm": round(fc_rain, 2),
        }

        return {
            "lat": round(lat, 2),
            "lon": round(lon, 2),
            "current": current,
            "forecastSummary": forecast_summary,
            "fetchedAt": fetched_at,
        }
