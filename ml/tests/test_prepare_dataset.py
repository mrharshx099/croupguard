"""Unit tests for CropGuard Phase 6 ML dataset preparation and Colab notebook."""

from __future__ import annotations

import ast
import csv
import json
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from ml.prepare_dataset import (  # noqa: E402
    DEFAULT_MAX_TOTAL_BYTES,
    TARGET_CLASSES,
    ImageRecord,
    SizeLimitExceededError,
    UnconfirmedOnionLabelError,
    classify_raw_folder,
    deduplicate_records,
    evaluate_inference_decision,
    hamming_distance,
    plan_selective_downloads,
    scan_extracted_dataset,
    stratified_split,
    write_manifests,
)


def _fake_mendeley_entries():
    return {
        "cotton": [
            {"filename": "Cotton_Original_Dataset.zip", "size": 58_090_000, "download_url": "https://example.test/cotton_orig.zip"},
            {"filename": "Cotton_Augmented_Dataset.zip", "size": 343_820_000, "download_url": "https://example.test/cotton_aug.zip"},
        ],
        "onion": [
            {"filename": "resized_onion_raw.rar", "size": 59_680_000, "download_url": "https://example.test/onion_raw.rar"},
            {"filename": "augment.rar", "size": 34_190_000, "download_url": "https://example.test/onion_aug.rar"},
        ],
        "groundnut": [
            {"filename": "Groundnut_Leaf_dataset.zip", "size": 111_910_000, "download_url": "https://example.test/gn.zip"},
            {"filename": "early_leaf_spot_1/img1.jpg", "size": 400_000, "download_url": "https://example.test/gn_loose.jpg"},
        ],
        "turmeric": [
            {"filename": "blotch_(1).jpg", "path": "Turmeric/Original/Blotch", "size": 850_400_000, "download_url": "https://example.test/tb.jpg"},
            {"filename": "healthy_(1).jpg", "path": "Turmeric/Original/Healthy", "size": 829_750_000, "download_url": "https://example.test/th.jpg"},
            {"filename": "aphids_(1).jpg", "path": "Turmeric/Original/Aphids", "size": 798_000_000, "download_url": "https://example.test/ta.jpg"},
            {"filename": "leaf_spot_(1).jpg", "path": "Turmeric/Original/Leaf_Spot", "size": 681_570_000, "download_url": "https://example.test/tls.jpg"},
            {"filename": "blotch_aug_(1).jpg", "path": "Turmeric/Augmented/Blotch", "size": 15_170_000, "download_url": "https://example.test/taug.jpg"},
        ],
    }


def test_selective_download_plan_stays_under_2gb_and_blocks_full_turmeric():
    entries = _fake_mendeley_entries()
    planned, by_crop = plan_selective_downloads(entries, include_full_turmeric=False)

    filenames = {item.filename for item in planned}
    assert filenames == {
        "Cotton_Original_Dataset.zip",
        "resized_onion_raw.rar",
        "Groundnut_Leaf_dataset.zip",
        "blotch_(1).jpg",
        "healthy_(1).jpg",
    }
    assert sum(by_crop.values()) < DEFAULT_MAX_TOTAL_BYTES

    with pytest.raises(SizeLimitExceededError):
        plan_selective_downloads(entries, include_full_turmeric=True)


def test_folder_classification_and_onion_leaf_blight_guard():
    assert classify_raw_folder("cotton", ("Original", "Bacterial Blight")) == "cotton__bacterial_blight"
    assert classify_raw_folder("cotton", ("Original", "Alternaria Leaf Spot")) == "cotton__alternaria_leaf_spot"
    assert classify_raw_folder("cotton", ("Augmented", "Healthy")) == "skip_augmented"
    assert classify_raw_folder("cotton", ("Original", "Fusarium Wilt")) == "ood"

    assert classify_raw_folder("onion", ("Purple Blotch",)) == "onion__purple_blotch"
    assert classify_raw_folder("onion", ("Iris yellow virus",)) == "ood"
    assert classify_raw_folder("onion", ("Chilli Healthy",)) == "skip_other_crop"
    assert classify_raw_folder("onion", ("Leaf Blight",), confirm_onion_leaf_blight=False) == "unconfirmed_onion_leaf_blight"
    assert classify_raw_folder("onion", ("Leaf Blight",), confirm_onion_leaf_blight=True) == "onion__stemphylium_blight"

    assert classify_raw_folder("turmeric", ("blotch",)) == "turmeric__leaf_blotch"
    assert classify_raw_folder("turmeric", ("Leaf_Spot",)) == "ood"
    assert classify_raw_folder("groundnut", ("early_leaf_spot_1",)) == "groundnut__early_leaf_spot"
    assert classify_raw_folder("groundnut", ("late_leaf_spot_1",)) == "groundnut__late_leaf_spot"
    assert classify_raw_folder("groundnut", ("rust_1",)) == "groundnut__rust"
    assert classify_raw_folder("groundnut", ("nutrition_deficiency_1",)) == "ood"


def test_scan_deduplicate_and_zero_leakage_stratified_split(tmp_path: Path):
    # Create synthetic tiny files covering multiple classes, an exact duplicate,
    # a near-duplicate dHash, an augmented folder to skip, and an OOD class.
    extracted = tmp_path / "extracted"
    for i in range(10):
        p1 = extracted / "cotton" / "Bacterial Blight" / f"bb_{i}.jpg"
        p1.parent.mkdir(parents=True, exist_ok=True)
        p1.write_bytes(f"cotton-bb-{i}".encode())

        p2 = extracted / "onion" / "Purple Blotch" / f"pb_{i}.jpg"
        p2.parent.mkdir(parents=True, exist_ok=True)
        p2.write_bytes(f"onion-pb-{i}".encode())

    # Exact duplicate file in same class
    dup = extracted / "cotton" / "Bacterial Blight" / "bb_dup.jpg"
    dup.write_bytes(b"cotton-bb-0")

    # Near duplicate (custom dhash distance <= 4)
    near_dup = extracted / "cotton" / "Bacterial Blight" / "bb_near.jpg"
    near_dup.write_bytes(b"cotton-bb-near")

    # Augmented file must be excluded completely
    aug = extracted / "cotton" / "Augmented" / "Bacterial Blight" / "aug_0.jpg"
    aug.parent.mkdir(parents=True, exist_ok=True)
    aug.write_bytes(b"aug-data")

    # OOD file + unconfirmed Onion Leaf Blight
    ood_file = extracted / "onion" / "Iris yellow virus" / "iyv_0.jpg"
    ood_file.parent.mkdir(parents=True, exist_ok=True)
    ood_file.write_bytes(b"iyv-0")

    blight_file = extracted / "onion" / "Leaf Blight" / "lb_0.jpg"
    blight_file.parent.mkdir(parents=True, exist_ok=True)
    blight_file.write_bytes(b"lb-0")

    with pytest.raises(UnconfirmedOnionLabelError):
        scan_extracted_dataset(extracted, confirm_onion_leaf_blight=False, strict_onion_confirm=True)

    # Custom distinct dhashes except bb_near matching bb_0 by 1 bit
    distinct_hashes = {
        "bb_0.jpg": "0000000000000000",
        "bb_near.jpg": "0000000000000001",
    }

    def deterministic_dhash(path: Path) -> str:
        if path.name in distinct_hashes:
            return distinct_hashes[path.name]
        import hashlib as _hashlib

        return _hashlib.sha256(path.name.encode()).hexdigest()[:16]

    targets, oods, skipped = scan_extracted_dataset(
        extracted,
        confirm_onion_leaf_blight=False,
        strict_onion_confirm=False,
        dhash_fn=deterministic_dhash,
    )
    assert skipped["skip_augmented"] == 1
    assert skipped["unconfirmed_onion_leaf_blight"] == 1
    assert len(oods) == 1
    assert len(targets) == 22  # 10 + 10 + exact dup + near dup

    deduped, stats = deduplicate_records(targets, dhash_max_distance=4)
    assert stats["exact_duplicates_removed"] == 1
    assert stats["near_duplicates_removed"] == 1
    assert stats["kept_count"] == 20

    splits = stratified_split(deduped, seed=42)
    assert len(splits["train"]) == 12
    assert len(splits["val"]) == 4
    assert len(splits["test"]) == 4

    manifest_path, ood_path, summary_path = write_manifests(
        splits,
        oods,
        tmp_path / "prepared",
        dedup_stats=stats,
        skipped_counts=skipped,
    )
    rows = list(csv.DictReader(manifest_path.open("r", encoding="utf-8")))
    assert len(rows) == 20
    assert ood_path.exists()
    summary = json.loads(summary_path.read_text(encoding="utf-8"))
    assert summary["deduplication"]["exact_duplicates_removed"] == 1
    assert summary["ood_count"] == 1


def test_hamming_distance_and_inference_rejection_policy():
    assert hamming_distance("0000000000000000", "000000000000000f") == 4

    # High-confidence in-crop disease
    probs = [0.01] * len(TARGET_CLASSES)
    idx_pb = TARGET_CLASSES.index("onion__purple_blotch")
    probs[idx_pb] = 0.89
    res = evaluate_inference_decision(probs, TARGET_CLASSES, expected_crop="onion")
    assert res["accepted"] is True
    assert res["predictedLabel"] == "purple_blotch"
    assert res["reason"] is None

    # Healthy leaf maps predictedLabel to None cleanly
    probs_h = [0.01] * len(TARGET_CLASSES)
    probs_h[TARGET_CLASSES.index("onion__healthy")] = 0.89
    res_h = evaluate_inference_decision(probs_h, TARGET_CLASSES, expected_crop="onion")
    assert res_h["accepted"] is True
    assert res_h["predictedLabel"] is None

    # Low-confidence photo rejected
    probs_low = [0.05] * len(TARGET_CLASSES)
    probs_low[idx_pb] = 0.45
    probs_low[TARGET_CLASSES.index("onion__stemphylium_blight")] = 0.30
    res_low = evaluate_inference_decision(probs_low, TARGET_CLASSES, expected_crop="onion", confidence_threshold=0.70)
    assert res_low["accepted"] is False
    assert res_low["reason"] == "low_confidence"

    # Wrong crop (cotton predicted when expected onion) rejected as unsupported_image
    probs_wrong = [0.01] * len(TARGET_CLASSES)
    probs_wrong[TARGET_CLASSES.index("cotton__bacterial_blight")] = 0.89
    res_wrong = evaluate_inference_decision(probs_wrong, TARGET_CLASSES, expected_crop="onion")
    assert res_wrong["accepted"] is False
    assert res_wrong["reason"] == "unsupported_image"


def test_colab_notebook_is_valid_mobilenetv3_only():
    nb_path = REPO_ROOT / "ml" / "cropguard_mobilenetv3_colab.ipynb"
    nb = json.loads(nb_path.read_text(encoding="utf-8"))
    raw_text = nb_path.read_text(encoding="utf-8").lower()

    assert "mobilenet_v3_large" in raw_text
    assert "efficientnet" not in raw_text
    assert nb["nbformat"] == 4

    for cell in nb["cells"]:
        if cell["cell_type"] != "code":
            continue
        lines = []
        for line in cell["source"]:
            stripped = line.lstrip()
            if stripped.startswith("!") or stripped.startswith("%"):
                continue
            lines.append(line)
        ast.parse("".join(lines))
