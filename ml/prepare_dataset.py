"""CropGuard Phase 6 Dataset Audit, Selective Downloader, Deduplicator, and Splitter.

Design goals (viva-friendly, zero-leakage):
1. Enforce a strict 2.0 GB total download cap by default. Full Turmeric on Mendeley
   is ~3.10 GB (> 2 GB), so only original `blotch` and `healthy` folders are selected
   unless explicitly overridden.
2. Never train on pre-augmented copies from Mendeley. Only original/raw folders enter
   the train/val/test pool.
3. Require explicit confirmation before mapping Onion's `Leaf Blight` folder to
   `onion__stemphylium_blight`, because Data in Brief 110524 Table 1 labels it as
   Stemphylium leaf blight while one summary sentence mentions Colletotrichum.
4. Remove exact (SHA-256) and near-duplicate (8x8 perceptual dHash) images BEFORE
   splitting into stratified 70% train / 15% validation / 15% test sets.
5. Keep excluded classes (e.g., Onion IYSV, Turmeric Aphids/Leaf Spot, Cotton Wilt,
   Groundnut Nutrition Deficiency) in a separate OOD manifest for testing rejection
   thresholds, never inside the 12 trained classes.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import random
import re
import shutil
import subprocess
import sys
import zipfile
from collections import defaultdict
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Callable, Iterable, Sequence

import httpx

try:
    from PIL import Image
except ImportError:  # Local unit-test venv may not have Pillow installed.
    Image = None


DEFAULT_MAX_TOTAL_BYTES = 2_000_000_000  # Strict 2.0 GB cap unless approved.
MENDELEY_API_BASE = "https://data.mendeley.com/public-api/datasets"
IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}

ONION_LEAF_BLIGHT_PAPER_NOTE = (
    "Data in Brief Vol. 54, Article 110524 (10.1016/j.dib.2024.110524) Table 1 "
    "lists 1,217 images under 'Leaf Blight (Stemphylium leaf blight)', while a "
    "narrative summary sentence also mentions Colletotrichum leaf blight. Verify "
    "extracted sample images/folders and pass --confirm-onion-leaf-blight before "
    "including it as onion__stemphylium_blight."
)

TARGET_CLASSES: tuple[str, ...] = (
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


@dataclass(frozen=True)
class DatasetSpec:
    crop: str
    dataset_id: str
    title: str
    licence: str


MENDELEY_DATASETS: dict[str, DatasetSpec] = {
    "cotton": DatasetSpec(
        crop="cotton",
        dataset_id="t9hgvk2h9p",
        title="Cotton Leaf Disease Dataset (Original + Augmented)",
        licence="CC BY 4.0",
    ),
    "onion": DatasetSpec(
        crop="onion",
        dataset_id="7nxxn4gj5s",
        title="Dataset of Chilli and Onion Plant Leaf Images",
        licence="CC BY 4.0",
    ),
    "turmeric": DatasetSpec(
        crop="turmeric",
        dataset_id="jtttfbx342",
        title="Turmeric Plant Leaf Disease Dataset",
        licence="CC BY 4.0",
    ),
    "groundnut": DatasetSpec(
        crop="groundnut",
        dataset_id="22p2vcbxfk",
        title="Groundnut Leaf Dataset",
        licence="CC BY 4.0",
    ),
}


@dataclass(frozen=True)
class PlannedDownload:
    crop: str
    filename: str
    relative_path: str
    size_bytes: int
    download_url: str


@dataclass(frozen=True)
class ImageRecord:
    crop: str
    label: str
    source_path: str
    sha256: str
    dhash: str | None
    folder_hint: str


class SizeLimitExceededError(RuntimeError):
    """Raised when planned downloads exceed the permitted byte limit."""


class UnconfirmedOnionLabelError(RuntimeError):
    """Raised when strict mode encounters unconfirmed Onion 'Leaf Blight'."""


def normalize_token(text: str) -> str:
    """Normalize folder/file labels to lowercase underscore tokens."""
    cleaned = re.sub(r"[^a-z0-9]+", "_", text.lower()).strip("_")
    return cleaned


def is_augmented_path(parts: Sequence[str]) -> bool:
    """Return True if any directory segment indicates pre-augmented data."""
    return any("augment" in normalize_token(part) for part in parts)


def _select_mendeley_files_for_crop(
    crop: str,
    entries: Sequence[dict],
    include_full_turmeric: bool = False,
) -> list[PlannedDownload]:
    """Select only original/unaugmented dataset files for each crop."""
    planned: list[PlannedDownload] = []
    for entry in entries:
        filename = str(entry.get("filename", "")).strip()
        if not filename:
            continue
        size = int(entry.get("size", 0))
        content_details = entry.get("content_details") or {}
        url = str(content_details.get("download_url") or entry.get("download_url") or "")
        rel_path = str(entry.get("path") or filename).strip("/")
        norm_name = normalize_token(filename)
        norm_path = normalize_token(rel_path)

        if crop == "cotton":
            if filename == "Cotton_Original_Dataset.zip" or "cotton_original_dataset" in norm_name:
                planned.append(PlannedDownload(crop, filename, filename, size, url))
        elif crop == "onion":
            if filename == "resized_onion_raw.rar" or "resized_onion_raw" in norm_name:
                planned.append(PlannedDownload(crop, filename, filename, size, url))
        elif crop == "groundnut":
            if filename == "Groundnut_Leaf_dataset.zip" or "groundnut_leaf_dataset" in norm_name:
                planned.append(PlannedDownload(crop, filename, filename, size, url))
        elif crop == "turmeric":
            if include_full_turmeric:
                planned.append(PlannedDownload(crop, filename, rel_path, size, url))
                continue
            if "augment" in norm_path or "augment" in norm_name or "224" in norm_path:
                continue
            # Full Turmeric bundle is ~3.10 GB (> 2 GB). Select ONLY original
            # high-res blotch_(...) and healthy_(...) images (~1.64 GB combined).
            if filename.lower().startswith("blotch_(") or "blotch" in norm_path:
                planned.append(
                    PlannedDownload(crop, filename, f"blotch/{filename}", size, url)
                )
            elif filename.lower().startswith("healthy_(") or "healthy" in norm_path:
                planned.append(
                    PlannedDownload(crop, filename, f"healthy/{filename}", size, url)
                )

    return planned


def fetch_mendeley_entries(
    dataset_id: str,
    client: httpx.Client | None = None,
) -> list[dict]:
    """Fetch file list JSON for a Mendeley dataset (paginating if needed)."""
    owns_client = client is None
    if client is None:
        client = httpx.Client(
            timeout=30.0,
            follow_redirects=True,
            headers={"User-Agent": "Mozilla/5.0 (CropGuard ML Prep)"},
        )
    try:
        url = f"{MENDELEY_API_BASE}/{dataset_id}"
        resp = client.get(url)
        resp.raise_for_status()
        payload = resp.json()
        files = list(payload.get("files") or [])
        return files
    finally:
        if owns_client:
            client.close()


def plan_selective_downloads(
    entries_by_crop: dict[str, Sequence[dict]],
    include_full_turmeric: bool = False,
    max_total_bytes: int = DEFAULT_MAX_TOTAL_BYTES,
) -> tuple[list[PlannedDownload], dict[str, int]]:
    """Build selective download plan and enforce strict byte cap before downloading."""
    all_downloads: list[PlannedDownload] = []
    bytes_by_crop: dict[str, int] = {}

    for crop, entries in entries_by_crop.items():
        selected = _select_mendeley_files_for_crop(
            crop,
            entries,
            include_full_turmeric=include_full_turmeric,
        )
        all_downloads.extend(selected)
        bytes_by_crop[crop] = sum(item.size_bytes for item in selected)

    total_bytes = sum(item.size_bytes for item in all_downloads)
    if total_bytes > max_total_bytes:
        total_gb = total_bytes / 1_000_000_000
        limit_gb = max_total_bytes / 1_000_000_000
        raise SizeLimitExceededError(
            f"Planned download size is {total_gb:.2f} GB ({total_bytes} bytes), "
            f"which exceeds the {limit_gb:.2f} GB cap. Refusing to download without "
            "explicit approval."
        )

    return all_downloads, bytes_by_crop


def download_planned_files(
    planned: Sequence[PlannedDownload],
    raw_dir: Path,
    client: httpx.Client | None = None,
) -> list[Path]:
    """Download each planned file if not already saved with matching byte size."""
    owns_client = client is None
    if client is None:
        client = httpx.Client(
            timeout=120.0,
            follow_redirects=True,
            headers={"User-Agent": "Mozilla/5.0 (CropGuard ML Prep)"},
        )
    saved_paths: list[Path] = []
    try:
        for item in planned:
            dest = raw_dir / item.crop / item.relative_path
            dest.parent.mkdir(parents=True, exist_ok=True)
            if dest.exists() and item.size_bytes > 0 and dest.stat().st_size == item.size_bytes:
                saved_paths.append(dest)
                continue
            if not item.download_url:
                raise ValueError(f"Missing download_url for {item.crop}/{item.filename}")
            with client.stream("GET", item.download_url) as resp:
                resp.raise_for_status()
                with dest.open("wb") as fh:
                    for chunk in resp.iter_bytes(chunk_size=1024 * 256):
                        fh.write(chunk)
            saved_paths.append(dest)
        return saved_paths
    finally:
        if owns_client:
            client.close()


def _extract_rar(archive_path: Path, target_dir: Path) -> None:
    """Extract a .rar archive using available system CLI (`unrar`, `unar`, or `bsdtar`)."""
    target_dir.mkdir(parents=True, exist_ok=True)
    if shutil.which("unrar"):
        subprocess.run(
            ["unrar", "x", "-o+", str(archive_path), str(target_dir) + "/"],
            check=True,
        )
        return
    if shutil.which("unar"):
        subprocess.run(
            ["unar", "-f", "-o", str(target_dir), str(archive_path)],
            check=True,
        )
        return
    if shutil.which("bsdtar"):
        subprocess.run(
            ["bsdtar", "-xf", str(archive_path), "-C", str(target_dir)],
            check=True,
        )
        return
    raise RuntimeError(
        f"Cannot extract {archive_path.name}: install 'unrar' (Colab: apt-get install -y unrar) "
        "or 'unar' first."
    )


def extract_archives(raw_dir: Path, extracted_dir: Path) -> None:
    """Extract .zip/.rar archives and copy loose raw images (e.g., Turmeric)."""
    for crop in MENDELEY_DATASETS:
        crop_raw = raw_dir / crop
        if not crop_raw.exists():
            continue
        crop_out = extracted_dir / crop
        crop_out.mkdir(parents=True, exist_ok=True)

        for path in sorted(crop_raw.rglob("*")):
            if not path.is_file():
                continue
            suffix = path.suffix.lower()
            if suffix == ".zip":
                with zipfile.ZipFile(path, "r") as zf:
                    zf.extractall(crop_out)
            elif suffix == ".rar":
                _extract_rar(path, crop_out)
            elif suffix in IMAGE_EXTENSIONS:
                rel = path.relative_to(crop_raw)
                dest = crop_out / rel
                dest.parent.mkdir(parents=True, exist_ok=True)
                if not dest.exists():
                    shutil.copy2(path, dest)


def classify_raw_folder(
    crop: str,
    folder_parts: Sequence[str],
    confirm_onion_leaf_blight: bool = False,
) -> str:
    """Map raw subfolder path segments to a CropGuard class, 'ood', or sentinel status.

    Returns one of:
    - A string in TARGET_CLASSES
    - 'ood' for real non-target diseases/deficiencies kept for rejection calibration
    - 'skip_augmented' for synthetic augmented directories
    - 'unconfirmed_onion_leaf_blight' when Onion Leaf Blight is encountered unconfirmed
    - 'skip_unknown' for unrelated wrapper/unrecognized directories
    """
    if is_augmented_path(folder_parts):
        return "skip_augmented"

    tokens = [normalize_token(part) for part in folder_parts if part]
    joined = "__".join(tokens)

    if crop == "cotton":
        if any("bacterial" in tok for tok in tokens):
            return "cotton__bacterial_blight"
        if any("alternaria" in tok for tok in tokens):
            return "cotton__alternaria_leaf_spot"
        if any(tok == "healthy" or tok.startswith("healthy_") or tok.endswith("_healthy") for tok in tokens):
            return "cotton__healthy"
        if any(
            k in joined
            for k in ("aphid", "army", "curl", "fusarium", "powdery", "target", "verticillium", "wilt")
        ):
            return "ood"
        return "skip_unknown"

    if crop == "onion":
        if "chilli" in joined or "chili" in joined:
            return "skip_other_crop"
        if any("purple" in tok for tok in tokens):
            return "onion__purple_blotch"
        if any("stemphylium" in tok for tok in tokens):
            return "onion__stemphylium_blight"
        if any("leaf_blight" in tok or tok == "blight" for tok in tokens):
            if confirm_onion_leaf_blight:
                return "onion__stemphylium_blight"
            return "unconfirmed_onion_leaf_blight"
        if any(tok == "healthy" or tok.startswith("healthy_") or tok.endswith("_healthy") for tok in tokens):
            return "onion__healthy"
        if any(k in joined for k in ("iris", "iyv", "iysv", "virus", "alternaria", "anthracnose")):
            return "ood"
        return "skip_unknown"

    if crop == "turmeric":
        if any("blotch" in tok for tok in tokens):
            return "turmeric__leaf_blotch"
        if any(tok == "healthy" or tok.startswith("healthy_") or tok.endswith("_healthy") for tok in tokens):
            return "turmeric__healthy"
        if any(k in joined for k in ("aphid", "leaf_spot", "rhizome")):
            return "ood"
        return "skip_unknown"

    if crop == "groundnut":
        if any("early_leaf_spot" in tok for tok in tokens):
            return "groundnut__early_leaf_spot"
        if any("late_leaf_spot" in tok for tok in tokens):
            return "groundnut__late_leaf_spot"
        if any(tok == "rust" or tok.startswith("rust_") or "early_rust" in tok for tok in tokens):
            return "groundnut__rust"
        if any(tok == "healthy" or tok.startswith("healthy_") or tok.endswith("_healthy") for tok in tokens):
            return "groundnut__healthy"
        if any(k in joined for k in ("nutrition", "deficiency", "dead")):
            return "ood"
        return "skip_unknown"

    raise ValueError(f"Unsupported crop: {crop}")


def compute_sha256(path: Path) -> str:
    """Return hex SHA-256 of file contents."""
    hasher = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 128), b""):
            hasher.update(chunk)
    return hasher.hexdigest()


def compute_dhash(path: Path, hash_size: int = 8) -> str | None:
    """Compute a 64-bit difference hash (dHash) using Pillow if available.

    Returns a 16-char hex string when Pillow is installed, or None when unavailable.
    """
    if Image is None:
        return None
    with Image.open(path) as img:
        gray = img.convert("L").resize(
            (hash_size + 1, hash_size), Image.Resampling.LANCZOS
        )
        pixels = list(gray.getdata())
    bits = 0
    for row in range(hash_size):
        offset = row * (hash_size + 1)
        for col in range(hash_size):
            bits = (bits << 1) | int(pixels[offset + col] > pixels[offset + col + 1])
    width = (hash_size * hash_size) // 4
    return f"{bits:0{width}x}"


def hamming_distance(hex_a: str, hex_b: str) -> int:
    """Return bit-wise Hamming distance between two equal-length hex hashes."""
    if len(hex_a) != len(hex_b):
        raise ValueError("Hashes must have equal length")
    return (int(hex_a, 16) ^ int(hex_b, 16)).bit_count()


def scan_extracted_dataset(
    extracted_dir: Path,
    confirm_onion_leaf_blight: bool = False,
    strict_onion_confirm: bool = True,
    dhash_fn: Callable[[Path], str | None] | None = compute_dhash,
) -> tuple[list[ImageRecord], list[ImageRecord], dict[str, int]]:
    """Walk extracted crop folders and classify images into target vs OOD records."""
    target_records: list[ImageRecord] = []
    ood_records: list[ImageRecord] = []
    skipped_counts: dict[str, int] = defaultdict(int)

    for crop in MENDELEY_DATASETS:
        crop_dir = extracted_dir / crop
        if not crop_dir.exists():
            continue
        for file_path in sorted(crop_dir.rglob("*")):
            if not file_path.is_file() or file_path.suffix.lower() not in IMAGE_EXTENSIONS:
                continue
            rel_parts = file_path.relative_to(crop_dir).parts[:-1]
            mapped = classify_raw_folder(
                crop,
                rel_parts,
                confirm_onion_leaf_blight=confirm_onion_leaf_blight,
            )
            if mapped == "unconfirmed_onion_leaf_blight":
                skipped_counts["unconfirmed_onion_leaf_blight"] += 1
                if strict_onion_confirm:
                    raise UnconfirmedOnionLabelError(
                        f"Found unconfirmed Onion folder {rel_parts}. {ONION_LEAF_BLIGHT_PAPER_NOTE}"
                    )
                continue
            if mapped.startswith("skip_"):
                skipped_counts[mapped] += 1
                continue

            record = ImageRecord(
                crop=crop,
                label=mapped,
                source_path=str(file_path),
                sha256=compute_sha256(file_path),
                dhash=dhash_fn(file_path) if dhash_fn is not None else None,
                folder_hint="/".join(rel_parts),
            )
            if mapped == "ood":
                ood_records.append(record)
            else:
                target_records.append(record)

    return target_records, ood_records, dict(skipped_counts)


def deduplicate_records(
    records: Sequence[ImageRecord],
    dhash_max_distance: int = 4,
) -> tuple[list[ImageRecord], dict[str, int]]:
    """Remove exact SHA-256 duplicates and near-duplicate dHash images before splitting.

    Within each crop, identical hashes or dHashes within `dhash_max_distance` are
    collapsed to the earliest deterministic sorted path so duplicate bursts never
    appear across both train and test splits.
    """
    sorted_records = sorted(records, key=lambda r: (r.crop, r.label, r.source_path))
    seen_sha: set[str] = set()
    kept: list[ImageRecord] = []
    kept_dhashes_by_crop: dict[str, list[str]] = defaultdict(list)

    exact_removed = 0
    near_removed = 0

    for rec in sorted_records:
        if rec.sha256 in seen_sha:
            exact_removed += 1
            continue

        is_near_dup = False
        if rec.dhash is not None:
            for existing_hash in kept_dhashes_by_crop[rec.crop]:
                if hamming_distance(rec.dhash, existing_hash) <= dhash_max_distance:
                    is_near_dup = True
                    break
        if is_near_dup:
            near_removed += 1
            continue

        seen_sha.add(rec.sha256)
        if rec.dhash is not None:
            kept_dhashes_by_crop[rec.crop].append(rec.dhash)
        kept.append(rec)

    return kept, {
        "input_count": len(sorted_records),
        "kept_count": len(kept),
        "exact_duplicates_removed": exact_removed,
        "near_duplicates_removed": near_removed,
    }


def stratified_split(
    records: Sequence[ImageRecord],
    train_ratio: float = 0.70,
    val_ratio: float = 0.15,
    test_ratio: float = 0.15,
    seed: int = 42,
) -> dict[str, list[ImageRecord]]:
    """Perform stratified train/val/test split per label with zero hash leakage."""
    total_ratio = train_ratio + val_ratio + test_ratio
    if abs(total_ratio - 1.0) > 1e-6:
        raise ValueError(f"Split ratios must sum to 1.0, got {total_ratio}")

    rng = random.Random(seed)
    by_label: dict[str, list[ImageRecord]] = defaultdict(list)
    for rec in records:
        by_label[rec.label].append(rec)

    splits: dict[str, list[ImageRecord]] = {"train": [], "val": [], "test": []}
    for label in sorted(by_label):
        bucket = sorted(by_label[label], key=lambda r: r.source_path)
        rng.shuffle(bucket)
        n = len(bucket)
        if n < 3:
            raise ValueError(
                f"Class {label} has only {n} unique images; need at least 3 to split "
                "into train/val/test without emptiness."
            )
        n_val = max(1, round(n * val_ratio))
        n_test = max(1, round(n * test_ratio))
        if n_val + n_test >= n:
            n_val = 1
            n_test = 1
        n_train = n - n_val - n_test

        splits["train"].extend(bucket[:n_train])
        splits["val"].extend(bucket[n_train : n_train + n_val])
        splits["test"].extend(bucket[n_train + n_val :])

    assert_zero_leakage(splits)
    return splits


def assert_zero_leakage(splits: dict[str, Sequence[ImageRecord]]) -> None:
    """Verify no source path or SHA-256 hash appears in more than one split."""
    split_shas: dict[str, set[str]] = {}
    split_paths: dict[str, set[str]] = {}
    for name, items in splits.items():
        split_shas[name] = {item.sha256 for item in items}
        split_paths[name] = {item.source_path for item in items}

    names = list(splits.keys())
    for i in range(len(names)):
        for j in range(i + 1, len(names)):
            a, b = names[i], names[j]
            sha_overlap = split_shas[a] & split_shas[b]
            path_overlap = split_paths[a] & split_paths[b]
            if sha_overlap or path_overlap:
                raise AssertionError(
                    f"Data leakage detected between {a} and {b}: "
                    f"{len(sha_overlap)} shared SHA-256, {len(path_overlap)} shared paths."
                )


def write_manifests(
    splits: dict[str, Sequence[ImageRecord]],
    ood_records: Sequence[ImageRecord],
    output_dir: Path,
    dedup_stats: dict[str, int],
    skipped_counts: dict[str, int],
) -> tuple[Path, Path, Path]:
    """Write manifest.csv, ood_manifest.csv, and split_summary.json."""
    output_dir.mkdir(parents=True, exist_ok=True)
    manifest_path = output_dir / "manifest.csv"
    ood_path = output_dir / "ood_manifest.csv"
    summary_path = output_dir / "split_summary.json"

    with manifest_path.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(
            fh,
            fieldnames=["split", "crop", "label", "source_path", "sha256", "dhash", "folder_hint"],
        )
        writer.writeheader()
        for split_name in ("train", "val", "test"):
            for rec in splits[split_name]:
                row = asdict(rec)
                row["split"] = split_name
                writer.writerow(row)

    with ood_path.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(
            fh,
            fieldnames=["crop", "label", "source_path", "sha256", "dhash", "folder_hint"],
        )
        writer.writeheader()
        for rec in ood_records:
            writer.writerow(asdict(rec))

    counts_per_class: dict[str, dict[str, int]] = defaultdict(
        lambda: {"train": 0, "val": 0, "test": 0, "total": 0}
    )
    for split_name in ("train", "val", "test"):
        for rec in splits[split_name]:
            counts_per_class[rec.label][split_name] += 1
            counts_per_class[rec.label]["total"] += 1

    summary = {
        "target_classes": list(TARGET_CLASSES),
        "deduplication": dedup_stats,
        "skipped": skipped_counts,
        "ood_count": len(ood_records),
        "split_totals": {name: len(items) for name, items in splits.items()},
        "per_class_counts": dict(sorted(counts_per_class.items())),
    }
    summary_path.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    return manifest_path, ood_path, summary_path


def evaluate_inference_decision(
    probabilities: Sequence[float],
    class_names: Sequence[str],
    expected_crop: str,
    confidence_threshold: float = 0.70,
    crop_match_min_sum: float = 0.50,
    model_version: str = "mobilenet_v3_large_v1",
) -> dict:
    """Shared inference rejection policy matching backend LeafAnalysisResponse.

    Rejects:
    - Predicted crop mismatch or low probability mass on expected crop -> 'unsupported_image'
    - Low top confidence below confidence_threshold -> 'low_confidence'
    Maps healthy class (`<crop>__healthy`) cleanly to `predictedLabel: None` with `accepted: True`
    so the Risk Engine treats a healthy leaf as no foliar disease detected.
    """
    if len(probabilities) != len(class_names) or not probabilities:
        raise ValueError("probabilities and class_names must be non-empty and same length")

    best_idx = max(range(len(probabilities)), key=lambda i: probabilities[i])
    best_class = class_names[best_idx]
    best_prob = float(probabilities[best_idx])

    pred_crop, pred_disease = best_class.split("__", 1)
    expected_crop_mass = sum(
        float(prob)
        for prob, cls_name in zip(probabilities, class_names)
        if cls_name.startswith(f"{expected_crop}__")
    )

    if pred_crop != expected_crop or expected_crop_mass < crop_match_min_sum:
        return {
            "accepted": False,
            "predictedLabel": None,
            "confidence": round(best_prob, 4),
            "modelVersion": model_version,
            "reason": "unsupported_image",
        }

    if best_prob < confidence_threshold:
        return {
            "accepted": False,
            "predictedLabel": None,
            "confidence": round(best_prob, 4),
            "modelVersion": model_version,
            "reason": "low_confidence",
        }

    return {
        "accepted": True,
        "predictedLabel": None if pred_disease == "healthy" else pred_disease,
        "confidence": round(best_prob, 4),
        "modelVersion": model_version,
        "reason": None,
    }


def _cmd_inspect(args: argparse.Namespace) -> int:
    entries_by_crop: dict[str, list[dict]] = {}
    for crop, spec in MENDELEY_DATASETS.items():
        entries_by_crop[crop] = fetch_mendeley_entries(spec.dataset_id)

    planned, bytes_by_crop = plan_selective_downloads(
        entries_by_crop,
        include_full_turmeric=args.include_full_turmeric,
        max_total_bytes=int(args.max_total_gb * 1_000_000_000),
    )
    total_bytes = sum(bytes_by_crop.values())
    print("CropGuard Mendeley Selective Download Plan:")
    for crop, size in bytes_by_crop.items():
        count = sum(1 for item in planned if item.crop == crop)
        print(f"  - {crop:10s}: {count:4d} item(s), {size / 1_000_000:8.2f} MB")
    print(f"  Total planned: {total_bytes / 1_000_000_000:.3f} GB (cap: {args.max_total_gb:.2f} GB)")
    print(f"Note: {ONION_LEAF_BLIGHT_PAPER_NOTE}")
    return 0


def _cmd_download(args: argparse.Namespace) -> int:
    entries_by_crop = {
        crop: fetch_mendeley_entries(spec.dataset_id)
        for crop, spec in MENDELEY_DATASETS.items()
    }
    planned, bytes_by_crop = plan_selective_downloads(
        entries_by_crop,
        include_full_turmeric=args.include_full_turmeric,
        max_total_bytes=int(args.max_total_gb * 1_000_000_000),
    )
    print(
        f"Downloading {len(planned)} items totaling "
        f"{sum(bytes_by_crop.values()) / 1_000_000_000:.3f} GB into {args.raw_dir}..."
    )
    download_planned_files(planned, Path(args.raw_dir))
    extract_archives(Path(args.raw_dir), Path(args.extracted_dir))
    print("Download and extraction finished.")
    return 0


def _cmd_prepare(args: argparse.Namespace) -> int:
    targets, oods, skipped = scan_extracted_dataset(
        Path(args.extracted_dir),
        confirm_onion_leaf_blight=args.confirm_onion_leaf_blight,
        strict_onion_confirm=not args.skip_unconfirmed_onion,
    )
    deduped, dedup_stats = deduplicate_records(
        targets,
        dhash_max_distance=args.dhash_threshold,
    )
    splits = stratified_split(deduped, seed=args.seed)
    manifest_path, ood_path, summary_path = write_manifests(
        splits,
        oods,
        Path(args.output_dir),
        dedup_stats=dedup_stats,
        skipped_counts=skipped,
    )
    print(f"Wrote {manifest_path}, {ood_path}, {summary_path}")
    print(json.dumps(dedup_stats, indent=2))
    return 0


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="CropGuard Phase 6 Dataset Preparation")
    sub = parser.add_subparsers(dest="command", required=True)

    p_inspect = sub.add_parser("inspect", help="Check Mendeley sizes against 2 GB cap")
    p_inspect.add_argument("--max-total-gb", type=float, default=2.0)
    p_inspect.add_argument("--include-full-turmeric", action="store_true")
    p_inspect.set_defaults(func=_cmd_inspect)

    p_dl = sub.add_parser("download", help="Download selective datasets (<2 GB) and extract")
    p_dl.add_argument("--raw-dir", default="ml/data/raw")
    p_dl.add_argument("--extracted-dir", default="ml/data/extracted")
    p_dl.add_argument("--max-total-gb", type=float, default=2.0)
    p_dl.add_argument("--include-full-turmeric", action="store_true")
    p_dl.set_defaults(func=_cmd_download)

    p_prep = sub.add_parser("prepare", help="Deduplicate and split 70/15/15 into manifests")
    p_prep.add_argument("--extracted-dir", default="ml/data/extracted")
    p_prep.add_argument("--output-dir", default="ml/data/prepared")
    p_prep.add_argument("--dhash-threshold", type=int, default=4)
    p_prep.add_argument("--seed", type=int, default=42)
    p_prep.add_argument(
        "--confirm-onion-leaf-blight",
        action="store_true",
        help="Map Onion Leaf Blight folder to onion__stemphylium_blight after verifying samples.",
    )
    p_prep.add_argument(
        "--skip-unconfirmed-onion",
        action="store_true",
        help="Skip unconfirmed Onion Leaf Blight instead of raising an error.",
    )
    p_prep.set_defaults(func=_cmd_prepare)
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_arg_parser()
    args = parser.parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
