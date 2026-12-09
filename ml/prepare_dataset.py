"""CropGuard Phase 6 Dataset Audit, Selective Downloader, Deduplicator, and Splitter.

Design goals:
1. Enforce a 2.0 GiB (2,147,483,648 bytes) download cap by default. Full Turmeric
   on Mendeley is 3.10 GiB (3.33 GB), so only original `blotch` and `healthy` folders
   (~1.64 GiB / 1.76 GB) are selected, skipping `aphids_disease`, `leaf_spot`,
   and all pre-augmented `aug_*` folders.
2. Onion COLD dataset (`7nxxn4gj5s.2`): extract `resized_onion_raw.rar` (62.58 MB)
   and inspect folder names + sample photos first.
   - If a folder is explicitly named `Stemphylium`, map it to `onion__stemphylium_blight`.
   - If it is named `Leaf Blight` (ambiguous between Stemphylium and Colletotrichum),
     keep it out of training (map to `ood` for rejection calibration) and train on
     `onion__purple_blotch` + `onion__healthy`, unless `--confirm-onion-leaf-blight`
     is explicitly supplied after visual inspection.
3. Remove exact duplicates (MD5) and near-duplicates (8x8 perceptual dHash) BEFORE
   stratified 70% / 15% / 15% splitting with fixed seed and zero leakage.
4. Generate `manifest.csv`, `ood_manifest.csv`, `class_counts.json`, and dynamic
   `labels.json` (11 classes if Onion Stemphylium is unconfirmed, 12 if confirmed).
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import random
import re
import shutil
import subprocess
import zipfile
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Callable, Sequence

import httpx

try:
    from PIL import Image, ImageOps
except ImportError:  # Local minimal venv may not have Pillow installed.
    Image = None
    ImageOps = None

BROWSER_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/126.0.0.0 Safari/537.36"
    ),
    "Accept": "*/*",
}


DEFAULT_MAX_TOTAL_BYTES = 2 * 1024 * 1024 * 1024  # 2.0 GiB cap
MENDELEY_API_BASE = "https://data.mendeley.com/public-api/datasets"
IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}

ONION_LEAF_BLIGHT_PAPER_NOTE = (
    "Data in Brief Vol. 54, Article 110524 (PMCID: PMC11170091) mentions both "
    "Stemphylium leaf blight and Colletotrichum leaf blight for the onion COLD dataset, "
    "while Mendeley (10.17632/7nxxn4gj5s.2) provides no folder-level mapping. Inspect "
    "extracted folders/samples before passing --confirm-onion-leaf-blight."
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

DEFAULT_NOT_SUPPORTED_DISEASES: tuple[str, ...] = (
    "onion__purple_blotch",
    "onion__stemphylium_blight",
    "turmeric__rhizome_rot",
)

UNSUPPORTED_REASONS: dict[str, str] = {
    "onion__purple_blotch": "too_few_images",
    "onion__stemphylium_blight": "ambiguous_mixed_label",
    "turmeric__rhizome_rot": "soil_borne_not_foliar",
}

NON_DIAGNOSTIC_NOTE = (
    "Automated visual screening suggestion only, not a confirmed diagnosis. "
    "Consult an agriculture officer before spraying."
)


@dataclass(frozen=True)
class DatasetSpec:
    crop: str
    dataset_id: str
    doi: str
    title: str
    licence: str


MENDELEY_DATASETS: dict[str, DatasetSpec] = {
    "cotton": DatasetSpec(
        crop="cotton",
        dataset_id="t9hgvk2h9p",
        doi="10.17632/t9hgvk2h9p.1",
        title="Cotton Leaf Disease Dataset (Original + Augmented)",
        licence="CC BY 4.0",
    ),
    "onion": DatasetSpec(
        crop="onion",
        dataset_id="7nxxn4gj5s",
        doi="10.17632/7nxxn4gj5s.2",
        title="COLD: Dataset of Chilli and Onion Plant Leaf Images",
        licence="CC BY 4.0",
    ),
    "groundnut": DatasetSpec(
        crop="groundnut",
        dataset_id="22p2vcbxfk",
        doi="10.17632/22p2vcbxfk.3",
        title="Groundnut Leaf Dataset",
        licence="CC BY 4.0",
    ),
    "turmeric": DatasetSpec(
        crop="turmeric",
        dataset_id="jtttfbx342",
        doi="10.17632/jtttfbx342.2",
        title="Turmeric Plant Leaf Disease Dataset",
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
    md5: str
    dhash: str | None
    folder_hint: str


class SizeLimitExceededError(RuntimeError):
    """Raised when planned downloads exceed the permitted byte limit."""


def normalize_token(text: str) -> str:
    """Normalize folder/file labels to lowercase underscore tokens."""
    return re.sub(r"[^a-z0-9]+", "_", text.lower()).strip("_")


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
            if filename == "onion dataset resized.rar" or "onion_dataset_resized" in norm_name:
                planned.append(PlannedDownload(crop, filename, "onion dataset resized.rar", size, url))
        elif crop == "groundnut":
            if filename == "Groundnut_Leaf_dataset.zip" or "groundnut_leaf_dataset" in norm_name:
                planned.append(PlannedDownload(crop, filename, filename, size, url))
        elif crop == "turmeric":
            if include_full_turmeric:
                planned.append(PlannedDownload(crop, filename, rel_path, size, url))
                continue
            if (
                "augment" in norm_path
                or "augment" in norm_name
                or norm_name.startswith("aug_")
                or "224" in norm_path
            ):
                continue
            # Full Turmeric bundle is 3.10 GiB (> 2 GiB). Download ONLY original
            # blotch (~892 MB) and healthy (~870 MB) folders, skipping aphids and leaf_spot.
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
    """Fetch file list JSON for a Mendeley dataset."""
    owns_client = client is None
    if client is None:
        client = httpx.Client(
            timeout=30.0,
            follow_redirects=True,
            headers={**BROWSER_HEADERS, "Referer": f"https://data.mendeley.com/datasets/{dataset_id}"},
        )
    try:
        resp = client.get(f"{MENDELEY_API_BASE}/{dataset_id}")
        resp.raise_for_status()
        return list(resp.json().get("files") or [])
    finally:
        if owns_client:
            client.close()


def plan_selective_downloads(
    entries_by_crop: dict[str, Sequence[dict]],
    include_full_turmeric: bool = False,
    max_total_bytes: int = DEFAULT_MAX_TOTAL_BYTES,
) -> tuple[list[PlannedDownload], dict[str, int]]:
    """Build selective download plan and enforce byte cap before downloading."""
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
        total_gib = total_bytes / (1024 ** 3)
        limit_gib = max_total_bytes / (1024 ** 3)
        raise SizeLimitExceededError(
            f"Planned download size is {total_gib:.2f} GiB ({total_bytes} bytes), "
            f"which exceeds the {limit_gib:.2f} GiB cap."
        )

    return all_downloads, bytes_by_crop


class MendeleyForbiddenError(RuntimeError):
    """Raised when Mendeley returns HTTP 403 so caller can give the manual page URL."""


def _download_single(item: PlannedDownload, raw_dir: Path, client: httpx.Client) -> Path:
    dest = raw_dir / item.crop / item.relative_path
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.exists() and item.size_bytes > 0 and dest.stat().st_size == item.size_bytes:
        return dest
    if not item.download_url:
        raise ValueError(f"Missing download_url for {item.crop}/{item.filename}")

    dataset_id = MENDELEY_DATASETS[item.crop].dataset_id
    headers = {**BROWSER_HEADERS, "Referer": f"https://data.mendeley.com/datasets/{dataset_id}"}
    last_exc: Exception | None = None
    for attempt in range(1, 4):
        try:
            with client.stream("GET", item.download_url, headers=headers) as resp:
                if resp.status_code == 403:
                    page_url = f"https://data.mendeley.com/datasets/{dataset_id}"
                    raise MendeleyForbiddenError(
                        f"HTTP 403 Forbidden for {item.crop}/{item.filename}. "
                        f"Download manually from: {page_url}"
                    )
                resp.raise_for_status()
                tmp_dest = dest.with_suffix(dest.suffix + ".part")
                with tmp_dest.open("wb") as fh:
                    for chunk in resp.iter_bytes(chunk_size=1024 * 256):
                        fh.write(chunk)
                tmp_dest.replace(dest)
            return dest
        except (httpx.TimeoutException, httpx.TransportError) as exc:
            last_exc = exc
            if attempt < 3:
                continue
    assert last_exc is not None
    raise last_exc


def download_planned_files(
    planned: Sequence[PlannedDownload],
    raw_dir: Path,
    client: httpx.Client | None = None,
    max_workers: int = 6,
) -> list[Path]:
    """Download each planned file concurrently (unless an explicit single client is supplied)."""
    if client is not None or max_workers <= 1 or len(planned) <= 1:
        owns_client = client is None
        active_client = client or httpx.Client(
            timeout=120.0,
            follow_redirects=True,
            headers=BROWSER_HEADERS,
        )
        try:
            return [_download_single(item, raw_dir, active_client) for item in planned]
        finally:
            if owns_client:
                active_client.close()

    results: list[Path | None] = [None] * len(planned)

    def _worker(idx: int, item: PlannedDownload) -> tuple[int, Path]:
        with httpx.Client(timeout=300.0, follow_redirects=True, headers=BROWSER_HEADERS) as worker_client:
            return idx, _download_single(item, raw_dir, worker_client)

    with ThreadPoolExecutor(max_workers=max_workers) as pool:
        futures = [pool.submit(_worker, i, item) for i, item in enumerate(planned)]
        done = 0
        for fut in as_completed(futures):
            idx, path = fut.result()
            results[idx] = path
            done += 1
            if done % 25 == 0 or done == len(planned):
                print(f"  Downloaded {done}/{len(planned)} files...", flush=True)
    return [p for p in results if p is not None]


def _extract_rar(archive_path: Path, target_dir: Path) -> None:
    """Extract a .rar archive using system CLI (`unrar`, `unar`, or `bsdtar`)."""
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


def extract_archives(raw_dir: Path, extracted_dir: Path, crops: Sequence[str] | None = None) -> None:
    """Extract .zip/.rar archives and copy loose raw images (e.g., Turmeric)."""
    target_crops = tuple(crops) if crops else tuple(MENDELEY_DATASETS.keys())
    for crop in target_crops:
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


def inspect_onion_folders(extracted_dir: Path, samples_per_folder: int = 6) -> dict[str, dict]:
    """List extracted Onion subfolders, image counts, and sample paths for visual inspection."""
    onion_dir = extracted_dir / "onion"
    summary: dict[str, dict] = {}
    if not onion_dir.exists():
        return summary

    by_folder: dict[str, list[Path]] = defaultdict(list)
    for file_path in sorted(onion_dir.rglob("*")):
        if file_path.is_file() and file_path.suffix.lower() in IMAGE_EXTENSIONS:
            rel_folder = str(file_path.parent.relative_to(onion_dir))
            by_folder[rel_folder].append(file_path)

    for folder in sorted(by_folder):
        paths = by_folder[folder]
        summary[folder] = {
            "count": len(paths),
            "samples": [str(p) for p in paths[:samples_per_folder]],
        }
    return summary


def classify_raw_folder(
    crop: str,
    folder_parts: Sequence[str],
    confirm_onion_leaf_blight: bool = False,
    include_onion_purple_blotch: bool = False,
) -> str:
    """Map raw subfolder segments to a CropGuard class, 'ood', '*_ood', or 'skip_*'."""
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
            return "onion__purple_blotch" if include_onion_purple_blotch else "not_supported_ood"
        has_stemphylium = any("stemphylium" in tok for tok in tokens)
        has_colletotrichum = any(
            ("colletotrichum" in tok or "collectrichum" in tok) for tok in tokens
        )
        # Mixed folder ('Stemphylium leaf blight and collectrichum leaf blight') or generic 'Leaf Blight'
        # is ambiguous: hold in OOD unless manually confirmed with --confirm-onion-leaf-blight.
        if has_stemphylium and not has_colletotrichum:
            return "onion__stemphylium_blight"
        if has_colletotrichum and not has_stemphylium:
            return "ood"
        if (has_stemphylium and has_colletotrichum) or any(
            "leaf_blight" in tok or tok == "blight" for tok in tokens
        ):
            if confirm_onion_leaf_blight:
                return "onion__stemphylium_blight"
            return "ambiguous_leaf_blight_ood"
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


def compute_md5(path: Path) -> str:
    """Return hex MD5 digest of file contents."""
    hasher = hashlib.md5(usedforsecurity=False)
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 128), b""):
            hasher.update(chunk)
    return hasher.hexdigest()


def compute_dhash(path: Path, hash_size: int = 8) -> str | None:
    """Compute a 64-bit difference hash (dHash) using Pillow if available."""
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
    include_onion_purple_blotch: bool = False,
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
                include_onion_purple_blotch=include_onion_purple_blotch,
            )
            if mapped.startswith("skip_"):
                skipped_counts[mapped] += 1
                continue

            if mapped in {"ambiguous_leaf_blight_ood", "not_supported_ood"}:
                key = (
                    "ambiguous_onion_leaf_blight_routed_to_ood"
                    if mapped == "ambiguous_leaf_blight_ood"
                    else "not_supported_routed_to_ood"
                )
                skipped_counts[key] += 1
                ood_records.append(
                    ImageRecord(
                        crop=crop,
                        label="ood",
                        source_path=str(file_path),
                        md5=compute_md5(file_path),
                        dhash=dhash_fn(file_path) if dhash_fn is not None else None,
                        folder_hint="/".join(rel_parts),
                    )
                )
                continue

            record = ImageRecord(
                crop=crop,
                label=mapped,
                source_path=str(file_path),
                md5=compute_md5(file_path),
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
    """Remove exact MD5 duplicates and near-duplicate dHash images before splitting."""
    sorted_records = sorted(records, key=lambda r: (r.crop, r.label, r.source_path))
    seen_md5: set[str] = set()
    kept: list[ImageRecord] = []
    kept_dhashes_by_crop: dict[str, list[str]] = defaultdict(list)

    exact_removed = 0
    near_removed = 0

    for rec in sorted_records:
        if rec.md5 in seen_md5:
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

        seen_md5.add(rec.md5)
        if rec.dhash is not None:
            kept_dhashes_by_crop[rec.crop].append(rec.dhash)
        kept.append(rec)

    return kept, {
        "input_count": len(sorted_records),
        "kept_count": len(kept),
        "exact_md5_duplicates_removed": exact_removed,
        "near_dhash_duplicates_removed": near_removed,
    }


def stratified_split(
    records: Sequence[ImageRecord],
    train_ratio: float = 0.70,
    val_ratio: float = 0.15,
    test_ratio: float = 0.15,
    seed: int = 42,
) -> dict[str, list[ImageRecord]]:
    """Perform stratified 70/15/15 train/val/test split per label with zero leakage."""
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
    """Verify no source path or MD5 hash appears in more than one split."""
    split_md5s: dict[str, set[str]] = {}
    split_paths: dict[str, set[str]] = {}
    for name, items in splits.items():
        split_md5s[name] = {item.md5 for item in items}
        split_paths[name] = {item.source_path for item in items}

    names = list(splits.keys())
    for i in range(len(names)):
        for j in range(i + 1, len(names)):
            a, b = names[i], names[j]
            md5_overlap = split_md5s[a] & split_md5s[b]
            path_overlap = split_paths[a] & split_paths[b]
            if md5_overlap or path_overlap:
                raise AssertionError(
                    f"Data leakage detected between {a} and {b}: "
                    f"{len(md5_overlap)} shared MD5, {len(path_overlap)} shared paths."
                )


def build_labels_payload(
    active_classes: Sequence[str],
    confirm_onion_leaf_blight: bool = False,
) -> dict:
    """Build dynamic labels.json structure adapting to active vs not-supported classes."""
    ordered = [c for c in TARGET_CLASSES if c in set(active_classes)]
    stemphylium_present = "onion__stemphylium_blight" in ordered
    not_supported = [c for c in DEFAULT_NOT_SUPPORTED_DISEASES if c not in ordered]
    return {
        "numClasses": len(ordered),
        "classes": ordered,
        "notSupported": not_supported,
        "unsupportedReasons": {c: UNSUPPORTED_REASONS[c] for c in not_supported if c in UNSUPPORTED_REASONS},
        "stemphyliumActive": stemphylium_present,
        "stemphyliumConfirmedManually": bool(confirm_onion_leaf_blight and stemphylium_present),
        "excludedClasses": not_supported,
    }


def write_manifests(
    splits: dict[str, Sequence[ImageRecord]],
    ood_records: Sequence[ImageRecord],
    output_dir: Path,
    dedup_stats: dict[str, int],
    skipped_counts: dict[str, int],
    confirm_onion_leaf_blight: bool = False,
) -> dict[str, Path]:
    """Write manifest.csv, ood_manifest.csv, class_counts.json, and labels.json."""
    output_dir.mkdir(parents=True, exist_ok=True)
    manifest_path = output_dir / "manifest.csv"
    ood_path = output_dir / "ood_manifest.csv"
    counts_path = output_dir / "class_counts.json"
    labels_path = output_dir / "labels.json"

    with manifest_path.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(
            fh,
            fieldnames=["split", "crop", "label", "source_path", "md5", "dhash", "folder_hint"],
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
            fieldnames=["crop", "label", "source_path", "md5", "dhash", "folder_hint"],
        )
        writer.writeheader()
        for rec in ood_records:
            writer.writerow(asdict(rec))

    counts_per_class: dict[str, dict[str, int]] = defaultdict(
        lambda: {"train": 0, "val": 0, "test": 0, "total": 0}
    )
    present_classes: set[str] = set()
    for split_name in ("train", "val", "test"):
        for rec in splits[split_name]:
            present_classes.add(rec.label)
            counts_per_class[rec.label][split_name] += 1
            counts_per_class[rec.label]["total"] += 1

    labels_payload = build_labels_payload(
        sorted(present_classes),
        confirm_onion_leaf_blight=confirm_onion_leaf_blight,
    )
    labels_path.write_text(json.dumps(labels_payload, indent=2), encoding="utf-8")

    class_counts_report = {
        "numActiveClasses": labels_payload["numClasses"],
        "activeClasses": labels_payload["classes"],
        "notSupported": labels_payload["notSupported"],
        "unsupportedReasons": labels_payload["unsupportedReasons"],
        "stemphyliumActive": labels_payload["stemphyliumActive"],
        "deduplication": dedup_stats,
        "skipped": skipped_counts,
        "oodCount": len(ood_records),
        "splitTotals": {name: len(items) for name, items in splits.items()},
        "perClassCounts": dict(sorted(counts_per_class.items())),
    }
    counts_path.write_text(json.dumps(class_counts_report, indent=2), encoding="utf-8")
    return {
        "manifest": manifest_path,
        "ood_manifest": ood_path,
        "class_counts": counts_path,
        "labels": labels_path,
    }


def evaluate_inference_decision(
    probabilities: Sequence[float],
    class_names: Sequence[str],
    expected_crop: str,
    confidence_threshold: float = 0.70,
    crop_match_min_sum: float = 0.50,
    model_version: str = "mobilenet_v3_large_v1",
) -> dict:
    """Shared calibrated prediction and rejection policy for evaluation & backend.

    Order of checks:
    1. Low confidence (`best_prob < confidence_threshold`) -> `accepted: False`, `reason: "low_confidence"`
    2. Crop mismatch (`pred_crop != expected_crop` or low expected crop mass) -> `accepted: False`, `reason: "wrong_crop"`
    3. Otherwise -> `accepted: True`, returns top class label (`healthy` or disease id), crop, confidence, and non-diagnostic note.
    """
    if len(probabilities) != len(class_names) or not probabilities:
        raise ValueError("probabilities and class_names must be non-empty and same length")

    best_idx = max(range(len(probabilities)), key=lambda i: probabilities[i])
    best_class = class_names[best_idx]
    best_prob = float(probabilities[best_idx])

    pred_crop, pred_label = best_class.split("__", 1)
    expected_crop_mass = sum(
        float(prob)
        for prob, cls_name in zip(probabilities, class_names)
        if cls_name.startswith(f"{expected_crop}__")
    )

    if best_prob < confidence_threshold:
        return {
            "accepted": False,
            "predictedLabel": None,
            "predictedCrop": pred_crop,
            "confidence": round(best_prob, 4),
            "modelVersion": model_version,
            "reason": "low_confidence",
            "note": NON_DIAGNOSTIC_NOTE,
        }

    if pred_crop != expected_crop or expected_crop_mass < crop_match_min_sum:
        return {
            "accepted": False,
            "predictedLabel": None,
            "predictedCrop": pred_crop,
            "confidence": round(best_prob, 4),
            "modelVersion": model_version,
            "reason": "wrong_crop",
            "note": NON_DIAGNOSTIC_NOTE,
        }

    return {
        "accepted": True,
        "predictedLabel": pred_label,
        "predictedCrop": pred_crop,
        "confidence": round(best_prob, 4),
        "modelVersion": model_version,
        "reason": None,
        "note": NON_DIAGNOSTIC_NOTE,
    }


def _cmd_inspect(args: argparse.Namespace) -> int:
    entries_by_crop = {
        crop: fetch_mendeley_entries(spec.dataset_id)
        for crop, spec in MENDELEY_DATASETS.items()
    }
    planned, bytes_by_crop = plan_selective_downloads(
        entries_by_crop,
        include_full_turmeric=args.include_full_turmeric,
        max_total_bytes=int(args.max_total_gib * (1024 ** 3)),
    )
    total_bytes = sum(bytes_by_crop.values())
    print("CropGuard Mendeley Selective Download Plan:")
    for crop, size in bytes_by_crop.items():
        count = sum(1 for item in planned if item.crop == crop)
        print(f"  - {crop:10s}: {count:4d} item(s), {size / 1e6:8.2f} MB ({size / (1024 ** 2):7.2f} MiB)")
    print(f"  Total planned: {total_bytes / 1e9:.3f} GB / {total_bytes / (1024 ** 3):.3f} GiB (cap: {args.max_total_gib:.2f} GiB)")
    print(f"Note: {ONION_LEAF_BLIGHT_PAPER_NOTE}")
    return 0


def _cmd_download_onion_sample(args: argparse.Namespace) -> int:
    entries = fetch_mendeley_entries(MENDELEY_DATASETS["onion"].dataset_id)
    planned, _ = plan_selective_downloads({"onion": entries})
    download_planned_files(planned, Path(args.raw_dir))
    extract_archives(Path(args.raw_dir), Path(args.extracted_dir), crops=["onion"])
    folders = inspect_onion_folders(Path(args.extracted_dir))
    print("Extracted Onion folders:")
    print(json.dumps(folders, indent=2))
    return 0


def _cmd_download(args: argparse.Namespace) -> int:
    selected_crops = (
        [c.strip().lower() for c in args.crops.split(",") if c.strip()]
        if getattr(args, "crops", "")
        else list(MENDELEY_DATASETS.keys())
    )
    entries_by_crop = {
        crop: fetch_mendeley_entries(MENDELEY_DATASETS[crop].dataset_id)
        for crop in selected_crops
    }
    planned, bytes_by_crop = plan_selective_downloads(
        entries_by_crop,
        include_full_turmeric=args.include_full_turmeric,
        max_total_bytes=int(args.max_total_gib * (1024 ** 3)),
    )
    print(
        f"Downloading {len(planned)} items totaling "
        f"{sum(bytes_by_crop.values()) / (1024 ** 3):.3f} GiB into {args.raw_dir}...",
        flush=True,
    )
    download_planned_files(planned, Path(args.raw_dir))
    extract_archives(Path(args.raw_dir), Path(args.extracted_dir), crops=selected_crops)
    print("Download and extraction finished.", flush=True)
    return 0


def _cmd_prepare(args: argparse.Namespace) -> int:
    targets, oods, skipped = scan_extracted_dataset(
        Path(args.extracted_dir),
        confirm_onion_leaf_blight=args.confirm_onion_leaf_blight,
        include_onion_purple_blotch=args.include_onion_purple_blotch,
    )
    deduped, dedup_stats = deduplicate_records(
        targets,
        dhash_max_distance=args.dhash_threshold,
    )
    splits = stratified_split(deduped, seed=args.seed)
    outputs = write_manifests(
        splits,
        oods,
        Path(args.output_dir),
        dedup_stats=dedup_stats,
        skipped_counts=skipped,
        confirm_onion_leaf_blight=args.confirm_onion_leaf_blight,
    )
    print(json.dumps({k: str(v) for k, v in outputs.items()}, indent=2))
    print(Path(outputs["class_counts"]).read_text(encoding="utf-8"))
    if args.package_zip:
        pkg = package_prepared_dataset(
            Path(args.output_dir),
            Path(args.package_zip),
            short_side=args.short_side,
        )
        print(f"Packaged bundle: {pkg} ({pkg.stat().st_size / 1e6:.2f} MB)")
    return 0


def resize_short_side_to_jpeg(
    src_path: Path,
    dest_path: Path,
    short_side: int = 256,
    quality: int = 90,
) -> None:
    """Resize image so its shorter edge is `short_side` pixels and save compact JPEG."""
    dest_path.parent.mkdir(parents=True, exist_ok=True)
    if Image is None:
        shutil.copy2(src_path, dest_path)
        return
    with Image.open(src_path) as raw:
        img = ImageOps.exif_transpose(raw) if ImageOps is not None else raw
        img = img.convert("RGB")
        w, h = img.size
        if min(w, h) > 0:
            scale = short_side / min(w, h)
            new_w = max(short_side, round(w * scale))
            new_h = max(short_side, round(h * scale))
            if (new_w, new_h) != (w, h):
                img = img.resize((new_w, new_h), Image.Resampling.BILINEAR)
        img.save(dest_path, format="JPEG", quality=quality, optimize=True)


def package_prepared_dataset(
    prepared_dir: Path,
    output_zip: Path,
    short_side: int = 256,
    quality: int = 90,
) -> Path:
    """Resize prepared images (short side=256px) and package manifests into ml_prepared.zip."""
    manifest_src = prepared_dir / "manifest.csv"
    ood_src = prepared_dir / "ood_manifest.csv"
    counts_src = prepared_dir / "class_counts.json"
    labels_src = prepared_dir / "labels.json"

    for req in (manifest_src, ood_src, counts_src, labels_src):
        if not req.is_file():
            raise FileNotFoundError(f"Missing prepared artifact: {req}")

    with manifest_src.open("r", encoding="utf-8") as fh:
        manifest_rows = list(csv.DictReader(fh))
    with ood_src.open("r", encoding="utf-8") as fh:
        ood_rows = list(csv.DictReader(fh))

    stage_dir = prepared_dir / "_bundle_stage"
    if stage_dir.exists():
        shutil.rmtree(stage_dir)
    stage_dir.mkdir(parents=True, exist_ok=True)

    try:
        rewritten_manifest: list[dict[str, str]] = []
        for idx, row in enumerate(manifest_rows):
            src = Path(row["source_path"])
            safe_stem = normalize_token(src.stem)[:40] or "img"
            rel_img = f"images/{row['split']}/{row['label']}/{idx:05d}_{safe_stem}.jpg"
            resize_short_side_to_jpeg(src, stage_dir / rel_img, short_side=short_side, quality=quality)
            rewritten_manifest.append({**row, "source_path": rel_img})

        rewritten_ood: list[dict[str, str]] = []
        for idx, row in enumerate(ood_rows):
            src = Path(row["source_path"])
            safe_stem = normalize_token(src.stem)[:40] or "ood"
            rel_img = f"images/ood/{row['crop']}/{idx:05d}_{safe_stem}.jpg"
            resize_short_side_to_jpeg(src, stage_dir / rel_img, short_side=short_side, quality=quality)
            rewritten_ood.append({**row, "source_path": rel_img})

        with (stage_dir / "manifest.csv").open("w", newline="", encoding="utf-8") as fh:
            writer = csv.DictWriter(
                fh,
                fieldnames=["split", "crop", "label", "source_path", "md5", "dhash", "folder_hint"],
            )
            writer.writeheader()
            writer.writerows(rewritten_manifest)

        with (stage_dir / "ood_manifest.csv").open("w", newline="", encoding="utf-8") as fh:
            writer = csv.DictWriter(
                fh,
                fieldnames=["crop", "label", "source_path", "md5", "dhash", "folder_hint"],
            )
            writer.writeheader()
            writer.writerows(rewritten_ood)

        shutil.copy2(counts_src, stage_dir / "class_counts.json")
        shutil.copy2(labels_src, stage_dir / "labels.json")

        output_zip.parent.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(output_zip, "w", compression=zipfile.ZIP_DEFLATED) as zf:
            for item in sorted(stage_dir.rglob("*")):
                if item.is_file():
                    zf.write(item, item.relative_to(stage_dir))
    finally:
        if stage_dir.exists():
            shutil.rmtree(stage_dir)

    return output_zip


def _cmd_package(args: argparse.Namespace) -> int:
    zip_path = package_prepared_dataset(
        Path(args.prepared_dir),
        Path(args.output_zip),
        short_side=args.short_side,
        quality=args.quality,
    )
    size_mb = zip_path.stat().st_size / 1e6
    print(f"Created {zip_path} ({size_mb:.2f} MB)")
    return 0


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="CropGuard Phase 6 Dataset Preparation")
    sub = parser.add_subparsers(dest="command", required=True)

    p_inspect = sub.add_parser("inspect", help="Check Mendeley sizes against 2.0 GiB cap")
    p_inspect.add_argument("--max-total-gib", type=float, default=2.0)
    p_inspect.add_argument("--include-full-turmeric", action="store_true")
    p_inspect.set_defaults(func=_cmd_inspect)

    p_onion = sub.add_parser("inspect-onion", help="Download resized_onion_raw.rar only and list folders")
    p_onion.add_argument("--raw-dir", default="ml/data/raw")
    p_onion.add_argument("--extracted-dir", default="ml/data/extracted")
    p_onion.set_defaults(func=_cmd_download_onion_sample)

    p_dl = sub.add_parser("download", help="Download selective datasets (<2.0 GiB) and extract")
    p_dl.add_argument("--raw-dir", default="ml/data/raw")
    p_dl.add_argument("--extracted-dir", default="ml/data/extracted")
    p_dl.add_argument("--max-total-gib", type=float, default=2.0)
    p_dl.add_argument("--include-full-turmeric", action="store_true")
    p_dl.add_argument("--crops", default="")
    p_dl.set_defaults(func=_cmd_download)

    p_prep = sub.add_parser("prepare", help="MD5 + dHash deduplicate and split 70/15/15")
    p_prep.add_argument("--extracted-dir", default="ml/data/extracted")
    p_prep.add_argument("--output-dir", default="ml/data/prepared")
    p_prep.add_argument("--dhash-threshold", type=int, default=4)
    p_prep.add_argument("--seed", type=int, default=42)
    p_prep.add_argument(
        "--confirm-onion-leaf-blight",
        action="store_true",
        help="Map ambiguous Onion Leaf Blight folder to onion__stemphylium_blight after viewing samples.",
    )
    p_prep.add_argument(
        "--include-onion-purple-blotch",
        action="store_true",
        help="Include onion__purple_blotch instead of marking it not supported (needs more samples).",
    )
    p_prep.add_argument(
        "--package-zip",
        default="",
        help="Optional path to write resized ml_prepared.zip bundle.",
    )
    p_prep.add_argument("--short-side", type=int, default=256)
    p_prep.set_defaults(func=_cmd_prepare)

    p_pkg = sub.add_parser("package", help="Resize prepared images and bundle ml_prepared.zip")
    p_pkg.add_argument("--prepared-dir", default="ml/data/prepared")
    p_pkg.add_argument("--output-zip", default="ml/data/ml_prepared.zip")
    p_pkg.add_argument("--short-side", type=int, default=256)
    p_pkg.add_argument("--quality", type=int, default=90)
    p_pkg.set_defaults(func=_cmd_package)
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_arg_parser()
    args = parser.parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
