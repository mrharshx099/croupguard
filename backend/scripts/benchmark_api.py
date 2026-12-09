"""Local API latency benchmark for CropGuard core endpoints.

Measures real HTTP round-trip latency (min, mean, p50, p95, max in ms) for:
  1. GET  /api/v1/health
  2. POST /api/v1/farms/{farm_id}/readings/manual
  3. POST /api/v1/farms/{farm_id}/assess

Usage against an already running local backend + Auth/Firestore emulators:
    FIRESTORE_EMULATOR_HOST=127.0.0.1:8080 \\
    FIREBASE_AUTH_EMULATOR_HOST=127.0.0.1:9099 \\
    FIREBASE_PROJECT_ID=demo-cropguard \\
    .venv/bin/python scripts/benchmark_api.py \\
      --base-url http://127.0.0.1:8000/api/v1 \\
      --requests 20 \\
      --emulator-setup
"""

from __future__ import annotations

import argparse
from datetime import datetime, timedelta, timezone
import json
import math
import os
from pathlib import Path
import statistics
import sys
import time
from typing import Any, Callable, Mapping, Optional
import urllib.parse

import httpx

BACKEND_ROOT = Path(__file__).resolve().parent.parent
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))


def percentile(sorted_values: list[float], pct: float) -> float:
    """Compute linear-interpolated percentile in [0, 100] from sorted sample latencies."""
    if not sorted_values:
        raise ValueError("Cannot compute percentile of an empty list.")
    if pct <= 0:
        return float(sorted_values[0])
    if pct >= 100:
        return float(sorted_values[-1])
    index = (len(sorted_values) - 1) * (pct / 100.0)
    low = math.floor(index)
    high = math.ceil(index)
    if low == high:
        return float(sorted_values[low])
    fraction = index - low
    return float(
        sorted_values[low] + (sorted_values[high] - sorted_values[low]) * fraction
    )


def summarize_latencies(latencies_ms: list[float]) -> dict[str, float]:
    """Return min, mean, p50, p95, and max statistics in milliseconds."""
    ordered = sorted(float(v) for v in latencies_ms)
    return {
        "count": len(ordered),
        "minMs": round(ordered[0], 2),
        "meanMs": round(statistics.fmean(ordered), 2),
        "p50Ms": round(percentile(ordered, 50.0), 2),
        "p95Ms": round(percentile(ordered, 95.0), 2),
        "maxMs": round(ordered[-1], 2),
    }


def _create_emulator_token(
    auth_host: str, client: Optional[httpx.Client] = None
) -> str:
    """Create a benchmark user in Firebase Auth Emulator and return its ID token."""
    url = (
        f"http://{auth_host}/identitytoolkit.googleapis.com/v1/"
        "accounts:signUp?key=fake-emulator-key"
    )
    payload = {"returnSecureToken": True}
    if client is not None:
        resp = client.post(url, json=payload, timeout=10.0)
    else:
        with httpx.Client(timeout=10.0) as tmp:
            resp = tmp.post(url, json=payload)
    resp.raise_for_status()
    return str(resp.json()["idToken"])


def _seed_emulator_weather_cache(lat: float, lon: float) -> None:
    """Seed one valid cached weather document into the local Firestore Emulator only."""
    if not os.environ.get("FIRESTORE_EMULATOR_HOST", "").strip():
        raise RuntimeError(
            "Refusing to seed weather_cache without FIRESTORE_EMULATOR_HOST set."
        )
    from app.db.firestore_repo import FirestoreRepository
    from app.services.weather_service import _grid_key

    repo = FirestoreRepository()
    now = datetime.now(timezone.utc)
    grid_key = _grid_key(lat, lon)
    repo.save_weather_cache(
        grid_key,
        {
            "lat": round(lat, 2),
            "lon": round(lon, 2),
            "current": {
                "tempC": 28.0,
                "humidityPct": 85.0,
                "rain24hMm": 0.0,
                "description": "local-benchmark-cached-weather",
            },
            "forecastSummary": {
                "minTempC": 22.0,
                "maxTempC": 31.0,
                "maxHumidityPct": 88.0,
                "rainMm": 0.0,
            },
            "fetchedAt": now,
            "expiresAt": now + timedelta(minutes=30),
        },
    )


def _time_requests(
    count: int,
    warmup: int,
    request_fn: Callable[[], httpx.Response],
    expected_statuses: tuple[int, ...],
) -> list[float]:
    for _ in range(max(0, warmup)):
        resp = request_fn()
        if resp.status_code not in expected_statuses:
            raise RuntimeError(
                f"Warmup request failed with HTTP {resp.status_code}: {resp.text[:240]}"
            )

    samples_ms: list[float] = []
    for _ in range(count):
        start = time.perf_counter()
        resp = request_fn()
        elapsed_ms = (time.perf_counter() - start) * 1000.0
        if resp.status_code not in expected_statuses:
            raise RuntimeError(
                f"Benchmark request failed with HTTP {resp.status_code}: {resp.text[:240]}"
            )
        samples_ms.append(elapsed_ms)
    return samples_ms


def run_benchmark(
    client: httpx.Client,
    base_url: str,
    requests_count: int,
    warmup_count: int,
    token: str,
    farm_id: str,
) -> dict[str, Any]:
    """Run health, soil reading, and risk assess latency benchmarks against base_url."""
    base = base_url.rstrip("/")
    headers = {"Authorization": f"Bearer {token}"}

    health_latencies = _time_requests(
        requests_count,
        warmup_count,
        lambda: client.get(f"{base}/health"),
        expected_statuses=(200,),
    )
    reading_latencies = _time_requests(
        requests_count,
        warmup_count,
        lambda: client.post(
            f"{base}/farms/{urllib.parse.quote(farm_id)}/readings/manual",
            headers=headers,
            json={"soilMoisturePct": 44.0, "soilPh": 6.6},
        ),
        expected_statuses=(200, 201),
    )
    assess_latencies = _time_requests(
        requests_count,
        warmup_count,
        lambda: client.post(
            f"{base}/farms/{urllib.parse.quote(farm_id)}/assess",
            headers=headers,
            json={"insectReports": {"thrips": "low"}},
        ),
        expected_statuses=(200, 201),
    )

    return {
        "note": "Local HTTP benchmark measurements only; production cloud latency is not measured.",
        "measuredAtUtc": datetime.now(timezone.utc).isoformat(),
        "baseUrl": base,
        "requestsPerEndpoint": requests_count,
        "warmupPerEndpoint": warmup_count,
        "endpoints": {
            "GET /api/v1/health": summarize_latencies(health_latencies),
            "POST /api/v1/farms/{farmId}/readings/manual": summarize_latencies(
                reading_latencies
            ),
            "POST /api/v1/farms/{farmId}/assess": summarize_latencies(
                assess_latencies
            ),
        },
    }


def main(argv: Optional[list[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Benchmark CropGuard FastAPI latency.")
    parser.add_argument(
        "--base-url",
        default="http://127.0.0.1:8000/api/v1",
        help="Backend API base URL including /api/v1",
    )
    parser.add_argument("--requests", type=int, default=20, help="Measured requests N per endpoint")
    parser.add_argument("--warmup", type=int, default=3, help="Warmup requests per endpoint")
    parser.add_argument("--token", default="", help="Firebase ID token (or use --emulator-setup)")
    parser.add_argument("--farm-id", default="", help="Existing farm ID (or use --emulator-setup)")
    parser.add_argument(
        "--emulator-setup",
        action="store_true",
        help="Create user in Auth Emulator, seed cached weather in Firestore Emulator, and create a benchmark farm.",
    )
    args = parser.parse_args(argv)

    if args.requests <= 0:
        raise SystemExit("--requests must be positive.")

    token = args.token.strip()
    farm_id = args.farm_id.strip()

    with httpx.Client(timeout=30.0) as client:
        if args.emulator_setup:
            auth_host = os.environ.get("FIREBASE_AUTH_EMULATOR_HOST", "").strip()
            fs_host = os.environ.get("FIRESTORE_EMULATOR_HOST", "").strip()
            if not auth_host or not fs_host:
                raise SystemExit(
                    "--emulator-setup requires FIREBASE_AUTH_EMULATOR_HOST and FIRESTORE_EMULATOR_HOST."
                )
            if not token:
                token = _create_emulator_token(auth_host, client=client)
            lat, lon = 18.52, 73.86
            _seed_emulator_weather_cache(lat, lon)
            if not farm_id:
                farm_resp = client.post(
                    f"{args.base_url.rstrip('/')}/farms",
                    headers={"Authorization": f"Bearer {token}"},
                    json={
                        "name": "Benchmark Plot",
                        "crop": "onion",
                        "sowingDate": "2026-10-01",
                        "district": "Pune",
                        "latitude": lat,
                        "longitude": lon,
                    },
                )
                farm_resp.raise_for_status()
                farm_id = str(farm_resp.json()["farmId"])

        if not token or not farm_id:
            raise SystemExit(
                "Provide --token and --farm-id, or pass --emulator-setup against local Firebase Emulators."
            )

        report = run_benchmark(
            client=client,
            base_url=args.base_url,
            requests_count=args.requests,
            warmup_count=args.warmup,
            token=token,
            farm_id=farm_id,
        )
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
