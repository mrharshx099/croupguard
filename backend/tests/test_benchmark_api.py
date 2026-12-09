"""Unit tests for backend/scripts/benchmark_api.py."""

import httpx

from scripts.benchmark_api import percentile, run_benchmark, summarize_latencies


def test_percentile_and_summary_statistics() -> None:
    values = [10.0, 20.0, 30.0, 40.0, 50.0]
    assert percentile(values, 50.0) == 30.0
    assert round(percentile(values, 95.0), 2) == 48.0

    summary = summarize_latencies(values)
    assert summary["count"] == 5
    assert summary["minMs"] == 10.0
    assert summary["meanMs"] == 30.0
    assert summary["p50Ms"] == 30.0
    assert summary["p95Ms"] == 48.0
    assert summary["maxMs"] == 50.0


def test_run_benchmark_hits_expected_endpoints() -> None:
    seen_paths: list[tuple[str, str]] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen_paths.append((request.method, request.url.path))
        if request.url.path.endswith("/health"):
            return httpx.Response(200, json={"status": "ok"})
        if request.url.path.endswith("/readings/manual"):
            return httpx.Response(201, json={"readingId": "r1"})
        if request.url.path.endswith("/assess"):
            return httpx.Response(201, json={"assessmentId": "a1"})
        return httpx.Response(404)

    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        report = run_benchmark(
            client=client,
            base_url="http://127.0.0.1:8000/api/v1",
            requests_count=4,
            warmup_count=1,
            token="bench-token",
            farm_id="farm-123",
        )

    assert report["requestsPerEndpoint"] == 4
    assert report["warmupPerEndpoint"] == 1
    assert len(seen_paths) == 15  # (1 warmup + 4 measured) * 3 endpoints
    for endpoint_key in (
        "GET /api/v1/health",
        "POST /api/v1/farms/{farmId}/readings/manual",
        "POST /api/v1/farms/{farmId}/assess",
    ):
        stats = report["endpoints"][endpoint_key]
        assert stats["count"] == 4
        assert stats["p50Ms"] >= 0.0
        assert stats["p95Ms"] >= stats["p50Ms"]
