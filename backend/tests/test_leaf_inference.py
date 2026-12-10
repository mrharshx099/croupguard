"""Tests for CPU leaf CNN inference, temperature calibration, and rejection cases."""

from pathlib import Path
from typing import Sequence

import pytest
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


FIXTURES_DIR = Path(__file__).resolve().parent / "fixtures"
REAL_MODEL_DIR = Path(__file__).resolve().parents[2] / "ml" / "model"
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


def _setup_client(
    tmp_path: Path,
    service: LeafInferenceService,
    crop: str = "onion",
):
    repo = InMemoryRepo()
    farmer = AuthenticatedUser(uid="farmer-leaf", email="farmer@example.com")
    farm = repo.create_farm(
        "farmer-leaf",
        {
            "name": f"Maharashtra {crop.title()} Plot",
            "crop": crop,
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


def test_interpret_prediction_enforces_healthy_only_crops_and_070_floor():
    classes_10 = (
        "cotton__healthy",
        "cotton__bacterial_blight",
        "onion__healthy",
        "groundnut__healthy",
        "groundnut__rust",
    )
    # Even if a lower confidence threshold is passed, the 0.70 floor rejects 0.65 as unsure.
    # logits with diff exp(0.62)/(exp(0.62)+4) = 1.8589/5.8589 ~= 0.317; let's hit ~0.65:
    # exp(3.1)/(exp(3.1)+4) = 22.198/26.198 ~= 0.847; exp(2.0)/(exp(2.0)+4)=7.389/11.389=0.649
    low_logits = [0.0, 0.0, 0.0, 0.0, 2.0]
    low_res = interpret_prediction(
        low_logits,
        classes_10,
        expected_crop="groundnut",
        confidence_threshold=0.50,
    )
    assert low_res["accepted"] is False
    assert low_res["status"] == "unsure"
    assert low_res["reason"] == "low_confidence"
    assert low_res["predictedLabel"] is None

    # Low temperature T=0.25 inflates weak logits ([0, 1.15, 0, 0, 0] -> T0.25 > 0.70),
    # so raw T=1.0 max probability (< 0.45) and max logit (< 2.0) must still reject as unsure.
    inflated_logits = [0.0, 1.15, 0.0, 0.0, 0.0]
    guarded_res = interpret_prediction(
        inflated_logits,
        classes_10,
        expected_crop="cotton",
        temperature=0.25,
        confidence_threshold=0.70,
        raw_confidence_threshold=0.45,
        min_max_logit=2.0,
    )
    assert guarded_res["accepted"] is False
    assert guarded_res["status"] == "unsure"
    assert guarded_res["reason"] == "low_confidence"
    assert guarded_res["confidence"] < 0.45
    assert guarded_res["predictedLabel"] is None

    # High-confidence onion__healthy must return unsure when onion is in healthy_only_crops.
    onion_logits = [0.0, 0.0, 6.0, 0.0, 0.0]
    onion_res = interpret_prediction(
        onion_logits,
        classes_10,
        expected_crop="onion",
        healthy_only_crops=("onion",),
    )
    assert onion_res["accepted"] is False
    assert onion_res["status"] == "unsure"
    assert onion_res["reason"] == "unsupported_crop_diseases"
    assert onion_res["predictedLabel"] is None


@pytest.mark.skipif(
    not (REAL_MODEL_DIR / "model.onnx").is_file(),
    reason="ml/model/model.onnx is not present in workspace",
)
def test_real_onnx_leaf_nonleaf_and_onion_images(tmp_path: Path):
    service = LeafInferenceService(model_dir=REAL_MODEL_DIR)

    # 1. Real held-out leaf (groundnut rust) -> Experimental accepted prediction
    leaf_bytes = (FIXTURES_DIR / "groundnut_rust_test.jpg").read_bytes()
    client_leaf, farm_leaf_id, _ = _setup_client(tmp_path / "leaf", service, crop="groundnut")
    try:
        resp_leaf = client_leaf.post(
            f"/api/v1/farms/{farm_leaf_id}/leaf-analyze",
            data={"crop": "groundnut"},
            files={"file": ("groundnut_rust.jpg", leaf_bytes, "image/jpeg")},
        )
        assert resp_leaf.status_code == 201
        body_leaf = resp_leaf.json()
        assert body_leaf["accepted"] is True
        assert body_leaf["status"] == "experimental"
        assert body_leaf["predictedCrop"] == "groundnut"
        assert body_leaf["predictedLabel"] == "rust"
        assert body_leaf["confidence"] >= 0.70
        assert body_leaf["reason"] is None
    finally:
        app.dependency_overrides.clear()

    # 2. Synthetic & 14 real CC-licensed non-leaf photos (hands, soil, walls, asphalt, wood, gravel, clay)
    #    tested across all 4 farm crops -> 0 false accepts across every crop.
    non_leaf_dir = FIXTURES_DIR / "non_leaf"
    non_leaf_files = sorted(
        p for p in non_leaf_dir.iterdir() if p.suffix.lower() in (".jpg", ".jpeg", ".png")
    )
    assert len(non_leaf_files) >= 10

    false_accepts = 0
    for img_path in non_leaf_files:
        img_bytes = img_path.read_bytes()
        for expected_crop in ("cotton", "groundnut", "turmeric", "onion"):
            out = service.analyze(img_bytes, expected_crop=expected_crop)
            if out["accepted"]:
                false_accepts += 1
            assert out["accepted"] is False, (
                f"False accept for {img_path.name} on crop={expected_crop}: {out}"
            )
            assert out["status"] == "unsure"
            assert out["predictedLabel"] is None
    assert false_accepts == 0

    # Also exercise HTTP multipart upload on brick_wall_1.jpg (previously T=0.25 false-accepted on cotton)
    brick_bytes = (non_leaf_dir / "brick_wall_1.jpg").read_bytes()
    client_nl, farm_nl_id, _ = _setup_client(tmp_path / "nl", service, crop="cotton")
    try:
        resp_nl = client_nl.post(
            f"/api/v1/farms/{farm_nl_id}/leaf-analyze",
            data={"crop": "cotton"},
            files={"file": ("brick_wall_1.jpg", brick_bytes, "image/jpeg")},
        )
        assert resp_nl.status_code == 201
        body_nl = resp_nl.json()
        assert body_nl["accepted"] is False
        assert body_nl["status"] == "unsure"
        assert body_nl["reason"] == "low_confidence"
        assert body_nl["predictedLabel"] is None
    finally:
        app.dependency_overrides.clear()

    # 3. Real Onion leaf images (healthy test & purple blotch OOD) -> Unsure (never "healthy")
    client_on, farm_on_id, _ = _setup_client(tmp_path / "onion", service, crop="onion")
    try:
        for fname in ("onion_healthy_test.jpg", "onion_purple_blotch_ood.jpg"):
            onion_bytes = (FIXTURES_DIR / fname).read_bytes()
            resp_on = client_on.post(
                f"/api/v1/farms/{farm_on_id}/leaf-analyze",
                data={"crop": "onion"},
                files={"file": (fname, onion_bytes, "image/jpeg")},
            )
            assert resp_on.status_code == 201
            body_on = resp_on.json()
            assert body_on["accepted"] is False
            assert body_on["status"] == "unsure"
            assert body_on["reason"] == "unsupported_crop_diseases"
            assert body_on["predictedLabel"] is None
    finally:
        app.dependency_overrides.clear()


def test_default_backend_model_dir_and_leaf_model_dir_override(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
):
    import logging
    from app.config import get_settings
    from app.dependencies import _cached_leaf_inference
    from app.main import create_app

    backend_model_dir = Path(__file__).resolve().parents[1] / "models" / "leaf"
    assert (backend_model_dir / "model.onnx").is_file()
    assert (backend_model_dir / "model.onnx.data").is_file()
    assert (backend_model_dir / "labels.json").is_file()
    assert (backend_model_dir / "calibration.json").is_file()

    # 1. Default (no LEAF_MODEL_DIR override) resolves backend/models/leaf/, logs startup load,
    #    and /health reports modelLoaded: true.
    monkeypatch.delenv("LEAF_MODEL_DIR", raising=False)
    get_settings.cache_clear()
    _cached_leaf_inference.cache_clear()
    try:
        caplog.set_level(logging.INFO)
        with TestClient(create_app()) as client:
            health = client.get("/api/v1/health")
            assert health.status_code == 200
            assert health.json()["modelLoaded"] is True
        assert "Leaf ONNX model loaded from" in caplog.text

        # Default LeafInferenceService also loads backend/models/leaf/ directly
        default_service = LeafInferenceService()
        assert default_service.active_model_dir == backend_model_dir
        assert default_service.is_model_loaded() is True
        leaf_out = default_service.analyze(
            (FIXTURES_DIR / "groundnut_rust_test.jpg").read_bytes(),
            expected_crop="groundnut",
        )
        assert leaf_out["accepted"] is True
        assert leaf_out["predictedLabel"] == "rust"

        # 2. LEAF_MODEL_DIR override pointing to missing folder disables model cleanly.
        empty_dir = tmp_path / "override_missing"
        empty_dir.mkdir()
        monkeypatch.setenv("LEAF_MODEL_DIR", str(empty_dir))
        get_settings.cache_clear()
        _cached_leaf_inference.cache_clear()
        caplog.clear()
        with TestClient(create_app()) as override_client:
            override_health = override_client.get("/api/v1/health")
            assert override_health.status_code == 200
            assert override_health.json()["modelLoaded"] is False
        assert "Leaf ONNX model NOT loaded" in caplog.text
    finally:
        get_settings.cache_clear()
        _cached_leaf_inference.cache_clear()
