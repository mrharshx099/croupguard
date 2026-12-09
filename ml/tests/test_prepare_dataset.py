"""Unit tests for CropGuard Phase 6 ML dataset preparation and Colab notebook."""

from __future__ import annotations

import ast
import csv
import hashlib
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
    SizeLimitExceededError,
    build_labels_payload,
    classify_raw_folder,
    deduplicate_records,
    evaluate_inference_decision,
    hamming_distance,
    inspect_onion_folders,
    plan_selective_downloads,
    scan_extracted_dataset,
    stratified_split,
    write_manifests,
)


def _fake_mendeley_entries():
    return {
        "cotton": [
            {"filename": "Cotton_Original_Dataset.zip", "size": 60_910_234, "download_url": "https://example.test/cotton_orig.zip"},
            {"filename": "Cotton_Augmented_Dataset.zip", "size": 360_519_285, "download_url": "https://example.test/cotton_aug.zip"},
        ],
        "onion": [
            {"filename": "resized_onion_raw.rar", "size": 62_578_465, "download_url": "https://example.test/onion_raw.rar"},
            {"filename": "augment.rar", "size": 35_855_101, "download_url": "https://example.test/onion_aug.rar"},
        ],
        "groundnut": [
            {"filename": "Groundnut_Leaf_dataset.zip", "size": 117_033_315, "download_url": "https://example.test/gn.zip"},
            {"filename": "early_leaf_spot_1/img1.jpg", "size": 400_000, "download_url": "https://example.test/gn_loose.jpg"},
        ],
        "turmeric": [
            {"filename": "blotch_(1).jpg", "path": "Turmeric/Original/Blotch", "size": 891_710_000, "download_url": "https://example.test/tb.jpg"},
            {"filename": "healthy_(1).jpg", "path": "Turmeric/Original/Healthy", "size": 870_060_000, "download_url": "https://example.test/th.jpg"},
            {"filename": "aphids_(1).jpg", "path": "Turmeric/Original/Aphids", "size": 836_760_000, "download_url": "https://example.test/ta.jpg"},
            {"filename": "leaf_spot_(1).jpg", "path": "Turmeric/Original/Leaf_Spot", "size": 714_680_000, "download_url": "https://example.test/tls.jpg"},
            {"filename": "aug_blotch_(1).jpg", "path": "Turmeric/Aug", "size": 3_980_000, "download_url": "https://example.test/taug.jpg"},
        ],
    }


def test_selective_download_plan_stays_under_2gib_and_blocks_full_turmeric():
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


def test_folder_classification_and_onion_stemphylium_fallback():
    assert classify_raw_folder("cotton", ("Original", "Bacterial Blight")) == "cotton__bacterial_blight"
    assert classify_raw_folder("cotton", ("Original", "Alternaria Leaf Spot")) == "cotton__alternaria_leaf_spot"
    assert classify_raw_folder("cotton", ("Augmented", "Healthy")) == "skip_augmented"
    assert classify_raw_folder("cotton", ("Original", "Fusarium Wilt")) == "ood"

    # Explicit Stemphylium folder works without manual flag; ambiguous Leaf Blight routes to OOD unless confirmed
    assert classify_raw_folder("onion", ("Stemphylium Blight",), confirm_onion_leaf_blight=False) == "onion__stemphylium_blight"
    assert classify_raw_folder("onion", ("Leaf Blight",), confirm_onion_leaf_blight=False) == "ambiguous_leaf_blight_ood"
    assert classify_raw_folder("onion", ("Leaf Blight",), confirm_onion_leaf_blight=True) == "onion__stemphylium_blight"
    assert classify_raw_folder("onion", ("Colletotrichum",)) == "ood"
    assert classify_raw_folder("onion", ("Chilli Healthy",)) == "skip_other_crop"

    assert classify_raw_folder("turmeric", ("blotch",)) == "turmeric__leaf_blotch"
    assert classify_raw_folder("turmeric", ("Leaf_Spot",)) == "ood"
    assert classify_raw_folder("groundnut", ("early_leaf_spot_1",)) == "groundnut__early_leaf_spot"
    assert classify_raw_folder("groundnut", ("late_leaf_spot_1",)) == "groundnut__late_leaf_spot"
    assert classify_raw_folder("groundnut", ("rust_1",)) == "groundnut__rust"


def test_md5_dedup_ambiguous_leaf_blight_to_ood_and_dynamic_labels(tmp_path: Path):
    extracted = tmp_path / "extracted"
    for i in range(10):
        p1 = extracted / "cotton" / "Bacterial Blight" / f"bb_{i}.jpg"
        p1.parent.mkdir(parents=True, exist_ok=True)
        p1.write_bytes(f"cotton-bb-{i}".encode())

        p2 = extracted / "onion" / "Purple Blotch" / f"pb_{i}.jpg"
        p2.parent.mkdir(parents=True, exist_ok=True)
        p2.write_bytes(f"onion-pb-{i}".encode())

        p3 = extracted / "onion" / "Healthy" / f"oh_{i}.jpg"
        p3.parent.mkdir(parents=True, exist_ok=True)
        p3.write_bytes(f"onion-h-{i}".encode())

    # Exact MD5 duplicate + near dHash duplicate
    (extracted / "cotton" / "Bacterial Blight" / "bb_dup.jpg").write_bytes(b"cotton-bb-0")
    (extracted / "cotton" / "Bacterial Blight" / "bb_near.jpg").write_bytes(b"cotton-bb-near")

    # Augmented folder skipped + OOD Iris yellow virus + ambiguous Onion Leaf Blight
    aug = extracted / "cotton" / "Augmented" / "Bacterial Blight" / "aug_0.jpg"
    aug.parent.mkdir(parents=True, exist_ok=True)
    aug.write_bytes(b"aug-data")

    iyv = extracted / "onion" / "Iris yellow virus" / "iyv_0.jpg"
    iyv.parent.mkdir(parents=True, exist_ok=True)
    iyv.write_bytes(b"iyv-0")

    for i in range(5):
        lb = extracted / "onion" / "Leaf Blight" / f"lb_{i}.jpg"
        lb.parent.mkdir(parents=True, exist_ok=True)
        lb.write_bytes(f"lb-{i}".encode())

    onion_folders = inspect_onion_folders(extracted, samples_per_folder=3)
    assert onion_folders["Leaf Blight"]["count"] == 5
    assert len(onion_folders["Leaf Blight"]["samples"]) == 3

    distinct_hashes = {"bb_0.jpg": "0000000000000000", "bb_near.jpg": "0000000000000001"}

    def deterministic_dhash(path: Path) -> str:
        if path.name in distinct_hashes:
            return distinct_hashes[path.name]
        return hashlib.sha256(path.name.encode()).hexdigest()[:16]

    # Case A: unconfirmed Leaf Blight -> kept as OOD, NOT onion__stemphylium_blight
    targets, oods, skipped = scan_extracted_dataset(
        extracted,
        confirm_onion_leaf_blight=False,
        dhash_fn=deterministic_dhash,
    )
    assert skipped["skip_augmented"] == 1
    assert skipped["ambiguous_onion_leaf_blight_routed_to_ood"] == 5
    assert len(oods) == 6

    deduped, stats = deduplicate_records(targets, dhash_max_distance=4)
    assert stats["exact_md5_duplicates_removed"] == 1
    assert stats["near_dhash_duplicates_removed"] == 1

    splits = stratified_split(deduped, seed=42)
    outputs = write_manifests(
        splits,
        oods,
        tmp_path / "prepared",
        dedup_stats=stats,
        skipped_counts=skipped,
        confirm_onion_leaf_blight=False,
    )
    labels_json = json.loads(outputs["labels"].read_text(encoding="utf-8"))
    assert "onion__stemphylium_blight" not in labels_json["classes"]
    assert "onion__stemphylium_blight" in labels_json["excludedClasses"]

    counts_json = json.loads(outputs["class_counts"].read_text(encoding="utf-8"))
    assert counts_json["stemphyliumActive"] is False
    assert counts_json["oodCount"] == 6

    # Case B: manually confirmed Leaf Blight -> onion__stemphylium_blight is active
    targets_b, oods_b, _ = scan_extracted_dataset(
        extracted,
        confirm_onion_leaf_blight=True,
        dhash_fn=deterministic_dhash,
    )
    deduped_b, stats_b = deduplicate_records(targets_b, dhash_max_distance=4)
    splits_b = stratified_split(deduped_b, seed=42)
    outputs_b = write_manifests(
        splits_b,
        oods_b,
        tmp_path / "prepared_confirmed",
        dedup_stats=stats_b,
        skipped_counts={},
        confirm_onion_leaf_blight=True,
    )
    labels_b = json.loads(outputs_b["labels"].read_text(encoding="utf-8"))
    assert "onion__stemphylium_blight" in labels_b["classes"]
    assert labels_b["stemphyliumActive"] is True


def test_dynamic_labels_11_vs_12():
    eleven = [c for c in TARGET_CLASSES if c != "onion__stemphylium_blight"]
    payload_11 = build_labels_payload(eleven, confirm_onion_leaf_blight=False)
    assert payload_11["numClasses"] == 11
    assert payload_11["stemphyliumActive"] is False

    payload_12 = build_labels_payload(TARGET_CLASSES, confirm_onion_leaf_blight=True)
    assert payload_12["numClasses"] == 12
    assert payload_12["stemphyliumActive"] is True


def test_hamming_distance_and_inference_rejection_policy():
    assert hamming_distance("0000000000000000", "000000000000000f") == 4

    probs = [0.01] * len(TARGET_CLASSES)
    idx_pb = TARGET_CLASSES.index("onion__purple_blotch")
    probs[idx_pb] = 0.89
    res = evaluate_inference_decision(probs, TARGET_CLASSES, expected_crop="onion")
    assert res["accepted"] is True
    assert res["predictedLabel"] == "purple_blotch"
    assert res["predictedCrop"] == "onion"
    assert res["reason"] is None

    probs_low = [0.05] * len(TARGET_CLASSES)
    probs_low[idx_pb] = 0.45
    res_low = evaluate_inference_decision(probs_low, TARGET_CLASSES, expected_crop="onion", confidence_threshold=0.70)
    assert res_low["accepted"] is False
    assert res_low["reason"] == "low_confidence"

    probs_wrong = [0.01] * len(TARGET_CLASSES)
    probs_wrong[TARGET_CLASSES.index("cotton__bacterial_blight")] = 0.89
    res_wrong = evaluate_inference_decision(probs_wrong, TARGET_CLASSES, expected_crop="onion")
    assert res_wrong["accepted"] is False
    assert res_wrong["reason"] == "wrong_crop"


def test_train_colab_notebook_is_valid_mobilenetv3_only():
    nb_path = REPO_ROOT / "ml" / "train_colab.ipynb"
    nb = json.loads(nb_path.read_text(encoding="utf-8"))
    raw_text = nb_path.read_text(encoding="utf-8").lower()

    assert "mobilenet_v3_large" in raw_text
    assert "label_smoothing=0.1" in raw_text
    assert "cropguard_leaf_model" in raw_text
    assert "drive.mount" not in raw_text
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
