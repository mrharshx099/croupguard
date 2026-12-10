"""CPU inference service for CropGuard Phase 6 leaf disease CNN (ONNX / stub runner)."""

from __future__ import annotations

import io
import json
import math
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Collection, Protocol, Sequence

DEFAULT_MODEL_DIR = Path(__file__).resolve().parents[2] / "models" / "leaf"
DEFAULT_MEAN = (0.485, 0.456, 0.406)
DEFAULT_STD = (0.229, 0.224, 0.225)
MIN_CONFIDENCE_THRESHOLD = 0.70
DEFAULT_RAW_CONFIDENCE_THRESHOLD = 0.45
DEFAULT_MIN_MAX_LOGIT = 2.0
DEFAULT_NOT_SUPPORTED_DISEASES = (
    "onion__purple_blotch",
    "onion__stemphylium_blight",
    "turmeric__rhizome_rot",
)
NON_DIAGNOSTIC_NOTE = (
    "Automated visual screening suggestion only, not a confirmed diagnosis. "
    "Consult an agriculture officer before spraying."
)


class LeafModelRunner(Protocol):
    """Pluggable model runner interface for CPU inference and test stubs."""

    classes: tuple[str, ...]
    temperature: float
    confidence_threshold: float
    raw_confidence_threshold: float
    min_max_logit: float
    crop_match_min_sum: float
    model_version: str
    note: str

    def predict_logits(self, image_bytes: bytes) -> Sequence[float]:
        """Run forward pass and return raw class logits."""


def find_healthy_only_crops(classes: Sequence[str]) -> tuple[str, ...]:
    """Return crops whose active trained classes contain only `healthy` and no disease class."""
    by_crop: dict[str, list[str]] = {}
    for cls_name in classes:
        if "__" not in cls_name:
            continue
        crop, label = cls_name.split("__", 1)
        by_crop.setdefault(crop, []).append(label)
    return tuple(sorted(crop for crop, labels in by_crop.items() if labels == ["healthy"]))


def softmax_with_temperature(logits: Sequence[float], temperature: float = 1.0) -> list[float]:
    """Compute numerically stable softmax probabilities after temperature scaling."""
    if not logits:
        raise ValueError("logits must be non-empty")
    temp = max(float(temperature), 1e-4)
    scaled = [float(x) / temp for x in logits]
    max_val = max(scaled)
    exps = [math.exp(v - max_val) for v in scaled]
    denom = sum(exps) or 1.0
    return [v / denom for v in exps]


def interpret_prediction(
    logits: Sequence[float],
    classes: Sequence[str],
    expected_crop: str,
    temperature: float = 1.0,
    confidence_threshold: float = MIN_CONFIDENCE_THRESHOLD,
    raw_confidence_threshold: float = DEFAULT_RAW_CONFIDENCE_THRESHOLD,
    min_max_logit: float = DEFAULT_MIN_MAX_LOGIT,
    crop_match_min_sum: float = 0.50,
    healthy_only_crops: Collection[str] = (),
    model_version: str = "mobilenet_v3_large_v1",
    note: str = NON_DIAGNOSTIC_NOTE,
) -> dict[str, Any]:
    """Apply temperature scaling, 0.70 + raw T=1.0 + max-logit guards, crop check, and healthy-only crop unsure policy."""
    if len(logits) != len(classes):
        raise ValueError(
            f"Logits length ({len(logits)}) does not match classes length ({len(classes)})."
        )

    effective_threshold = max(float(confidence_threshold), MIN_CONFIDENCE_THRESHOLD)
    raw_probs = softmax_with_temperature(logits, temperature=1.0)
    probs = softmax_with_temperature(logits, temperature=temperature)
    best_idx = max(range(len(probs)), key=lambda i: probs[i])
    best_class = classes[best_idx]
    best_prob = float(probs[best_idx])
    best_raw_prob = float(raw_probs[best_idx])
    best_logit = float(logits[best_idx])

    if "__" in best_class:
        pred_crop, pred_label = best_class.split("__", 1)
    else:
        pred_crop, pred_label = expected_crop, best_class

    expected_crop_mass = sum(
        float(p)
        for p, cls_name in zip(probs, classes)
        if cls_name.startswith(f"{expected_crop}__")
    )

    failed_calibrated = best_prob < effective_threshold
    failed_non_leaf_guard = (
        best_raw_prob < float(raw_confidence_threshold)
        or best_logit < float(min_max_logit)
    )
    if failed_calibrated or failed_non_leaf_guard:
        reported_conf = best_prob if failed_calibrated else min(best_prob, best_raw_prob)
        return {
            "accepted": False,
            "status": "unsure",
            "predictedLabel": None,
            "predictedCrop": pred_crop,
            "confidence": round(reported_conf, 4),
            "modelVersion": model_version,
            "reason": "low_confidence",
            "note": note,
        }

    if pred_crop != expected_crop or expected_crop_mass < crop_match_min_sum:
        return {
            "accepted": False,
            "status": "unsure",
            "predictedLabel": None,
            "predictedCrop": pred_crop,
            "confidence": round(best_prob, 4),
            "modelVersion": model_version,
            "reason": "wrong_crop",
            "note": note,
        }

    healthy_only_set = set(healthy_only_crops)
    if pred_crop in healthy_only_set or expected_crop in healthy_only_set:
        return {
            "accepted": False,
            "status": "unsure",
            "predictedLabel": None,
            "predictedCrop": pred_crop,
            "confidence": round(best_prob, 4),
            "modelVersion": model_version,
            "reason": "unsupported_crop_diseases",
            "note": note,
        }

    return {
        "accepted": True,
        "status": "experimental",
        "predictedLabel": pred_label,
        "predictedCrop": pred_crop,
        "confidence": round(best_prob, 4),
        "modelVersion": model_version,
        "reason": None,
        "note": note,
    }


def preprocess_image_bytes(
    image_bytes: bytes,
    resize_size: int = 256,
    image_size: int = 224,
    mean: Sequence[float] = DEFAULT_MEAN,
    std: Sequence[float] = DEFAULT_STD,
) -> Any:
    """Preprocess JPEG/PNG bytes identically to torchvision eval transforms (NCHW float32)."""
    import numpy as np
    from PIL import Image, ImageOps

    with Image.open(io.BytesIO(image_bytes)) as raw:
        img = ImageOps.exif_transpose(raw).convert("RGB")
        w, h = img.size
        # torchvision.transforms.Resize(resize_size): shorter edge -> resize_size
        if w < h:
            new_w = resize_size
            new_h = max(1, round(h * (resize_size / w)))
        else:
            new_h = resize_size
            new_w = max(1, round(w * (resize_size / h)))
        resized = img.resize((new_w, new_h), Image.Resampling.BILINEAR)

        left = max(0, (new_w - image_size) // 2)
        top = max(0, (new_h - image_size) // 2)
        cropped = resized.crop((left, top, left + image_size, top + image_size))

    arr = np.asarray(cropped, dtype=np.float32) / 255.0
    mean_arr = np.asarray(mean, dtype=np.float32).reshape(1, 1, 3)
    std_arr = np.asarray(std, dtype=np.float32).reshape(1, 1, 3)
    normalized = (arr - mean_arr) / std_arr
    return np.transpose(normalized, (2, 0, 1))[np.newaxis, ...].astype(np.float32)


@dataclass
class OnnxLeafModelRunner:
    """Loads exported model.onnx, labels.json, and calibration.json for CPU inference."""

    model_path: Path
    classes: tuple[str, ...]
    not_supported: tuple[str, ...]
    healthy_only_crops: tuple[str, ...]
    temperature: float
    confidence_threshold: float
    raw_confidence_threshold: float
    min_max_logit: float
    crop_match_min_sum: float
    model_version: str
    note: str
    resize_size: int
    image_size: int
    mean: tuple[float, float, float]
    std: tuple[float, float, float]
    _session: Any = None

    @classmethod
    def from_dir(cls, model_dir: Path) -> "OnnxLeafModelRunner":
        labels_data = json.loads((model_dir / "labels.json").read_text(encoding="utf-8"))
        cal_data = json.loads((model_dir / "calibration.json").read_text(encoding="utf-8"))

        raw_classes = labels_data["classes"] if isinstance(labels_data, dict) else labels_data
        classes = tuple(str(c) for c in raw_classes)
        not_supported_raw = (
            labels_data.get("notSupported", list(DEFAULT_NOT_SUPPORTED_DISEASES))
            if isinstance(labels_data, dict)
            else list(DEFAULT_NOT_SUPPORTED_DISEASES)
        )
        not_supported = tuple(str(c) for c in not_supported_raw)

        detected_healthy_only = set(find_healthy_only_crops(classes))
        raw_healthy_only = (
            cal_data.get("healthyOnlyCrops")
            if isinstance(cal_data, dict) and "healthyOnlyCrops" in cal_data
            else (labels_data.get("healthyOnlyCrops", []) if isinstance(labels_data, dict) else [])
        )
        healthy_only_crops = tuple(
            sorted(detected_healthy_only | {str(c) for c in (raw_healthy_only or [])})
        )

        mean_raw = cal_data.get("mean", list(DEFAULT_MEAN))
        std_raw = cal_data.get("std", list(DEFAULT_STD))

        import onnxruntime as ort

        onnx_path = model_dir / "model.onnx"
        session = ort.InferenceSession(str(onnx_path), providers=["CPUExecutionProvider"])

        return cls(
            model_path=onnx_path,
            classes=classes,
            not_supported=not_supported,
            healthy_only_crops=healthy_only_crops,
            temperature=float(cal_data.get("temperature", 1.0)),
            confidence_threshold=max(
                float(cal_data.get("confidenceThreshold", MIN_CONFIDENCE_THRESHOLD)),
                MIN_CONFIDENCE_THRESHOLD,
            ),
            raw_confidence_threshold=float(
                cal_data.get("rawConfidenceThreshold", DEFAULT_RAW_CONFIDENCE_THRESHOLD)
            ),
            min_max_logit=float(cal_data.get("minMaxLogit", DEFAULT_MIN_MAX_LOGIT)),
            crop_match_min_sum=float(cal_data.get("cropMatchMinSum", 0.50)),
            model_version=str(cal_data.get("modelVersion", "mobilenet_v3_large_v1")),
            note=str(cal_data.get("note", NON_DIAGNOSTIC_NOTE)),
            resize_size=int(cal_data.get("resizeSize", 256)),
            image_size=int(cal_data.get("imageSize", 224)),
            mean=(float(mean_raw[0]), float(mean_raw[1]), float(mean_raw[2])),
            std=(float(std_raw[0]), float(std_raw[1]), float(std_raw[2])),
            _session=session,
        )

    def predict_logits(self, image_bytes: bytes) -> list[float]:
        tensor = preprocess_image_bytes(
            image_bytes,
            resize_size=self.resize_size,
            image_size=self.image_size,
            mean=self.mean,
            std=self.std,
        )
        input_name = self._session.get_inputs()[0].name
        outputs = self._session.run(None, {input_name: tensor})
        return [float(v) for v in outputs[0][0]]


def resolve_leaf_model_dir(
    explicit_dir: str | Path | None = None,
    env_override: str | None = None,
) -> Path:
    """Resolve leaf ONNX directory, preferring LEAF_MODEL_DIR override over backend/models/leaf."""
    if explicit_dir is not None and str(explicit_dir).strip():
        return Path(explicit_dir)

    override = (
        env_override
        if env_override is not None
        else os.getenv("LEAF_MODEL_DIR", "")
    ).strip()
    if override:
        override_path = Path(override)
        if not override_path.is_absolute():
            backend_root = Path(__file__).resolve().parents[2]
            if (backend_root / override_path).exists():
                return backend_root / override_path
        return override_path

    return DEFAULT_MODEL_DIR


class LeafInferenceService:
    """Runs leaf CNN inference when artifacts exist; otherwise returns 'Coming soon'."""

    REQUIRED_FILES = ("model.onnx", "labels.json", "calibration.json")

    def __init__(
        self,
        model_dir: str | Path | None = None,
        runner: LeafModelRunner | None = None,
        env_override: str | None = None,
    ) -> None:
        self._explicit_runner = runner
        self._model_dir: Path | None = (
            None
            if runner is not None
            else resolve_leaf_model_dir(explicit_dir=model_dir, env_override=env_override)
        )
        self._cached_runner: LeafModelRunner | None = None
        self._cached_mtimes: tuple[float, ...] | None = None

    @property
    def active_model_dir(self) -> Path | None:
        return self._model_dir

    def is_model_loaded(self) -> bool:
        """Return True when the model artifacts exist and load cleanly."""
        try:
            return self._resolve_runner() is not None
        except Exception:
            return False

    @staticmethod
    def unavailable_result() -> dict[str, Any]:
        """Response when the trained model files are absent on disk."""
        return {
            "accepted": False,
            "status": "unavailable",
            "predictedLabel": None,
            "predictedCrop": None,
            "confidence": 0.0,
            "modelVersion": "untrained",
            "reason": "ml_model_not_trained_yet",
            "note": None,
            "notSupportedDiseases": list(DEFAULT_NOT_SUPPORTED_DISEASES),
        }

    def _resolve_runner(self) -> LeafModelRunner | None:
        if self._explicit_runner is not None:
            return self._explicit_runner
        if self._model_dir is None:
            return None

        paths = [self._model_dir / name for name in self.REQUIRED_FILES]
        if not all(p.is_file() for p in paths):
            return None

        mtimes = tuple(p.stat().st_mtime for p in paths)
        if self._cached_runner is None or self._cached_mtimes != mtimes:
            self._cached_runner = OnnxLeafModelRunner.from_dir(self._model_dir)
            self._cached_mtimes = mtimes
        return self._cached_runner

    def analyze(self, image_bytes: bytes, expected_crop: str) -> dict[str, Any]:
        """Predict leaf class and apply calibrated confidence + crop rejection."""
        runner = self._resolve_runner()
        if runner is None:
            return self.unavailable_result()

        logits = runner.predict_logits(image_bytes)
        healthy_only = getattr(
            runner, "healthy_only_crops", find_healthy_only_crops(runner.classes)
        )
        raw_th = getattr(
            runner, "raw_confidence_threshold", DEFAULT_RAW_CONFIDENCE_THRESHOLD
        )
        min_logit = getattr(runner, "min_max_logit", DEFAULT_MIN_MAX_LOGIT)
        res = interpret_prediction(
            logits=logits,
            classes=runner.classes,
            expected_crop=expected_crop,
            temperature=runner.temperature,
            confidence_threshold=runner.confidence_threshold,
            raw_confidence_threshold=raw_th,
            min_max_logit=min_logit,
            crop_match_min_sum=runner.crop_match_min_sum,
            healthy_only_crops=healthy_only,
            model_version=runner.model_version,
            note=runner.note,
        )
        res["notSupportedDiseases"] = list(
            getattr(runner, "not_supported", DEFAULT_NOT_SUPPORTED_DISEASES)
        )
        return res
