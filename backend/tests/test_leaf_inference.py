"""Tests for CPU leaf CNN inference, temperature calibration, and rejection cases."""

from pathlib import Path
from typing import Sequence

from fastapi.testclient import TestClient

from app.auth.firebase_auth import AuthenticatedUser, get_current_user
from app.dependencies import (
    get_db_repo,
    get_image_store,
    get_leaf_inference_service,
)
from app.main import app
from app.services.leaf_inference import (
    NON_DIAGNOSTIC_NOTE,
    LeafInferenceService,
    interpret_prediction,
)
from app.storage.image_store import LocalImageStore
from tests.test_api import InMemoryRepo


PNG_MAGIC_BYTES = b"\x89PNG\r\n\x1a\n" + b"\x00" * 64

CLASSES_11 = (
    "cotton__healthy",
    "cotton__bacterial_blight",
    "cotton__alternaria_leaf_spot",
    "onion__healthy",
    "onion__purple_blotch",
    "turmeric__healthy",
    "turmeric__leaf_blotch",
    "groundnut__healthy",
    "groundnut__early_leaf_spot",
    "groundnut__late_leaf_spot",
    "groundnut__rust",
)

CLASSES_12 = (
    "cotton__healthy",
    "cotton__bacterial_blight",
    "cotton__alternaria_leaf_spot",
    "onion__healthy",
    "onion__purple_blotch",
    "onion__stemphylium_blight",
    "turmeric__healthy",
    "turmeric__leaf_blotch",
    "groundnut__healthy",
    "groundnut__early_leaf_spot",
    "groundnut__late_leaf_spot",
    "groundnut__rust",
)


class StubLeafRunner:
    """Tiny test-only model runner returning deterministic raw logits."""

    def __init__(
        self,
        logits: Sequence[float],
        classes: tuple[str, ...] = CLASSES_11,
        temperature: float = 1.0,
        confidence_threshold: float = 0.70,
    ) -> None:
        self.classes = classes
        self.temperature = temperature
        self.confidence_threshold = confidence_threshold
        self.crop_match_min_sum = 0.50
        self.model_version = "mobilenet_v3_large_stub_v1"
        self.note = NON_DIAGNOSTIC_NOTE
        self._logits = list(logits)

    def predict_logits(self, image_bytes: bytes) -> Sequence[float]:
        assert len(image_bytes) > 0
        return self._logits


def _setup_client(tmp_path: Path, service: LeafInferenceService):
    repo = InMemoryRepo()
    farmer = AuthenticatedUser(uid="farmer-leaf", email="farmer@example.com")
    farm = repo.create_farm(
        "farmer-leaf",
        {
            "name": "Nashik Onion Plot",
            "crop": "onion",
            "district": "Nashik",
            "lat": 19.9975,
            "lon": 73.7898,
            "sowingDate": "2026-10-01",
            "soilNpk": {},
        },
    )
    store = LocalImageStore(str(tmp_path / "leaf_images"))
    app.dependency_overrides[get_db_repo] = lambda: repo
    app.dependency_overrides[get_image_store] = lambda: store
    app.dependency_overrides[get_current_user] = lambda: farmer
    app.dependency_overrides[get_leaf_inference_service] = lambda: service
    return TestClient(app), farm["farmId"], repo


def test_leaf_analyze_returns_coming_soon_when_model_files_missing(tmp_path: Path):
    empty_model_dir = tmp_path / "missing_model"
    empty_model_dir.mkdir()
    service = LeafInferenceService(model_dir=empty_model_dir)
    client, farm_id, _ = _setup_client(tmp_path, service)
    try:
        resp = client.post(
            f"/api/v1/farms/{farm_id}/leaf-analyze",
            data={"crop": "onion"},
            files={"file": ("leaf.png", PNG_MAGIC_BYTES, "image/png")},
        )
        assert resp.status_code == 201
        body = resp.json()
        assert body["accepted"] is False
        assert body["reason"] == "ml_model_not_trained_yet"
        assert body["modelVersion"] == "untrained"
        assert body["predictedLabel"] is None
        assert set(body["notSupportedDiseases"]) == {
            "onion__purple_blotch",
            "onion__stemphylium_blight",
            "turmeric__rhizome_rot",
        }
    finally:
        app.dependency_overrides.clear()


def test_leaf_analyze_rejects_low_confidence_with_temperature_scaling(tmp_path: Path):
    # Mildly confident uncalibrated logits become < 0.70 after temperature=2.0
    logits = [0.0] * len(CLASSES_11)
    logits[CLASSES_11.index("onion__purple_blotch")] = 2.6

    # Without T=2.0 (~0.57 vs 10 zeros) let's make it clearly pass at T=1.0 and fail at T=2.0:
    # exp(3.4) / (exp(3.4) + 10) = 29.96 / 39.96 = 0.75 (passes at T=1)
    # exp(1.7) / (exp(1.7) + 10) = 5.47 / 15.47 = 0.354 (rejected at T=2.0)
    logits[CLASSES_11.index("onion__purple_blotch")] = 3.4
    unscaled = interpret_prediction(logits, CLASSES_11, expected_crop="onion", temperature=1.0)
    assert unscaled["accepted"] is True

    service = LeafInferenceService(
        runner=StubLeafRunner(logits=logits, classes=CLASSES_11, temperature=2.0)
    )
    client, farm_id, _ = _setup_client(tmp_path, service)
    try:
        resp = client.post(
            f"/api/v1/farms/{farm_id}/leaf-analyze",
            data={"crop": "onion"},
            files={"file": ("leaf.png", PNG_MAGIC_BYTES, "")},  # Also preserves empty-mime magic-byte check
        )
        assert resp.status_code == 201
        body = resp.json()
        assert body["accepted"] is False
        assert body["reason"] == "low_confidence"
        assert body["predictedLabel"] is None
        assert 0.0 < body["confidence"] < 0.70
        assert "not a confirmed diagnosis" in body["note"].lower()
    finally:
        app.dependency_overrides.clear()


def test_leaf_analyze_rejects_wrong_crop(tmp_path: Path):
    logits = [0.0] * len(CLASSES_11)
    logits[CLASSES_11.index("cotton__bacterial_blight")] = 6.0  # > 95% cotton on onion farm
    service = LeafInferenceService(
        runner=StubLeafRunner(logits=logits, classes=CLASSES_11, temperature=1.0)
    )
    client, farm_id, _ = _setup_client(tmp_path, service)
    try:
        resp = client.post(
            f"/api/v1/farms/{farm_id}/leaf-analyze",
            data={"crop": "onion"},
            files={"file": ("leaf.png", PNG_MAGIC_BYTES, "image/png")},
        )
        assert resp.status_code == 201
        body = resp.json()
        assert body["accepted"] is False
        assert body["reason"] == "wrong_crop"
        assert body["predictedCrop"] == "cotton"
        assert body["predictedLabel"] is None
        assert body["confidence"] >= 0.70
        assert "not a confirmed diagnosis" in body["note"].lower()
    finally:
        app.dependency_overrides.clear()


def test_leaf_analyze_accepts_disease_and_adapts_11_or_12_classes(tmp_path: Path):
    # 11-class (without stemphylium) predicts onion__purple_blotch
    logits_11 = [0.0] * len(CLASSES_11)
    logits_11[CLASSES_11.index("onion__purple_blotch")] = 6.0
    service_11 = LeafInferenceService(
        runner=StubLeafRunner(logits=logits_11, classes=CLASSES_11, temperature=1.0)
    )
    client, farm_id, _ = _setup_client(tmp_path, service_11)
    try:
        resp = client.post(
            f"/api/v1/farms/{farm_id}/leaf-analyze",
            data={"crop": "onion"},
            files={"file": ("leaf.png", PNG_MAGIC_BYTES, "image/png")},
        )
        assert resp.status_code == 201
        body = resp.json()
        assert body["accepted"] is True
        assert body["predictedLabel"] == "purple_blotch"
        assert body["predictedCrop"] == "onion"
        assert body["confidence"] > 0.90
        assert body["reason"] is None
        assert "suggestion" in body["note"].lower()
    finally:
        app.dependency_overrides.clear()

    # 12-class (with confirmed stemphylium) predicts onion__stemphylium_blight
    logits_12 = [0.0] * len(CLASSES_12)
    logits_12[CLASSES_12.index("onion__stemphylium_blight")] = 6.0
    service_12 = LeafInferenceService(
        runner=StubLeafRunner(logits=logits_12, classes=CLASSES_12, temperature=1.0)
    )
    client2, farm_id2, _ = _setup_client(tmp_path, service_12)
    try:
        resp2 = client2.post(
            f"/api/v1/farms/{farm_id2}/leaf-analyze",
            data={"crop": "onion"},
            files={"file": ("leaf.png", PNG_MAGIC_BYTES, "image/png")},
        )
        assert resp2.status_code == 201
        body2 = resp2.json()
        assert body2["accepted"] is True
        assert body2["predictedLabel"] == "stemphylium_blight"
        assert body2["predictedCrop"] == "onion"
    finally:
        app.dependency_overrides.clear()
