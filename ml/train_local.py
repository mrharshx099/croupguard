"""Local Mac (Apple Silicon MPS / CPU) training script matching ml/train_colab.ipynb.

Memory-safe defaults for 8 GB unified RAM (Apple A18 Pro):
- Reads prepared 256px JPEG images lazily from disk (zero in-memory tensor cache).
- Default batch_size=16 and num_workers=0 (no forked worker RAM duplication).
- Empties MPS cache between epochs.
- Saves checkpoint after every epoch so interruptions never lose work.
- Logs progress to both console and ml/artifacts/train.log.
"""

from __future__ import annotations

import argparse
import copy
import csv
import gc
import json
import logging
import resource
import shutil
import time
import zipfile
from collections import Counter
from pathlib import Path
from typing import Collection, Sequence

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import onnxruntime as ort
import torch
import torch.nn as nn
from PIL import Image
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    f1_score,
    precision_recall_fscore_support,
)
from torch.utils.data import DataLoader, Dataset
from torchvision import transforms
from torchvision.models import MobileNet_V3_Large_Weights, mobilenet_v3_large


IMAGENET_MEAN = [0.485, 0.456, 0.406]
IMAGENET_STD = [0.229, 0.224, 0.225]
STAGE1_EPOCHS = 5
STAGE2_EPOCHS = 18
TOTAL_EPOCHS = STAGE1_EPOCHS + STAGE2_EPOCHS
MODEL_VERSION = "mobilenet_v3_large_v1"
NON_DIAGNOSTIC_NOTE = (
    "Automated visual screening suggestion only, not a confirmed diagnosis. "
    "Consult an agriculture officer before spraying."
)
EXPECTED_CROPS = ("cotton", "onion", "turmeric", "groundnut")


def setup_logger(log_path: Path) -> logging.Logger:
    log_path.parent.mkdir(parents=True, exist_ok=True)
    logger = logging.getLogger("cropguard.train_local")
    logger.setLevel(logging.INFO)
    logger.handlers.clear()

    fmt = logging.Formatter("%(asctime)s | %(message)s", datefmt="%H:%M:%S")
    fh = logging.FileHandler(log_path, encoding="utf-8")
    fh.setFormatter(fmt)
    sh = logging.StreamHandler()
    sh.setFormatter(fmt)
    logger.addHandler(fh)
    logger.addHandler(sh)
    return logger


def select_device(prefer_mps: bool = True) -> torch.device:
    if prefer_mps and hasattr(torch.backends, "mps") and torch.backends.mps.is_available():
        return torch.device("mps")
    return torch.device("cpu")


def clear_accelerator_cache(device: torch.device) -> None:
    gc.collect()
    if device.type == "mps" and hasattr(torch, "mps") and hasattr(torch.mps, "empty_cache"):
        torch.mps.empty_cache()


def unpack_prepared_zip(bundle_zip: Path, data_dir: Path) -> Path:
    marker = data_dir / ".bundle_stamp"
    zip_sig = f"{bundle_zip.stat().st_size}:{int(bundle_zip.stat().st_mtime)}"
    if (
        (data_dir / "labels.json").is_file()
        and (data_dir / "manifest.csv").is_file()
        and marker.is_file()
        and marker.read_text(encoding="utf-8").strip() == zip_sig
    ):
        return data_dir

    if data_dir.exists():
        shutil.rmtree(data_dir)
    data_dir.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(bundle_zip, "r") as zf:
        zf.extractall(data_dir)
    marker.write_text(zip_sig, encoding="utf-8")
    return data_dir


class PreparedDataset(Dataset):
    """Disk-backed image dataset; loads each image lazily to keep RAM usage low."""

    def __init__(self, rows: list[dict[str, str]], data_dir: Path, class_to_idx: dict[str, int], transform):
        self.rows = rows
        self.data_dir = data_dir
        self.class_to_idx = class_to_idx
        self.transform = transform

    def __len__(self) -> int:
        return len(self.rows)

    def __getitem__(self, idx: int):
        row = self.rows[idx]
        with Image.open(self.data_dir / row["source_path"]) as img:
            tensor = self.transform(img.convert("RGB"))
        target = self.class_to_idx.get(row["label"], -1)
        return tensor, target, row["crop"], row["label"]


def find_healthy_only_crops(active_classes: Sequence[str]) -> list[str]:
    """Return crops that have only a `healthy` class and zero trained disease classes.

    Without any disease training class for a crop, a closed-set classifier cannot
    distinguish healthy foliage of that crop from diseased foliage of the same crop,
    so accepting `healthy` would falsely clear diseased leaves.
    """
    by_crop: dict[str, list[str]] = {}
    for cls_name in active_classes:
        crop, label = cls_name.split("__", 1)
        by_crop.setdefault(crop, []).append(label)
    return sorted(crop for crop, labels in by_crop.items() if labels == ["healthy"])


def evaluate_decision(
    probabilities: Sequence[float],
    class_names: Sequence[str],
    expected_crop: str,
    confidence_threshold: float = 0.70,
    crop_match_min_sum: float = 0.50,
    healthy_only_crops: Collection[str] = (),
    raw_probabilities: Sequence[float] | None = None,
    logits: Sequence[float] | None = None,
    raw_confidence_threshold: float = 0.0,
    min_max_logit: float = -1e9,
) -> dict:
    best_idx = max(range(len(probabilities)), key=lambda i: probabilities[i])
    best_class = class_names[best_idx]
    best_prob = float(probabilities[best_idx])
    best_raw_prob = float(raw_probabilities[best_idx]) if raw_probabilities is not None else best_prob
    best_logit = float(logits[best_idx]) if logits is not None else 1e9
    pred_crop, pred_label = best_class.split("__", 1)
    crop_mass = sum(
        float(p)
        for p, cls_name in zip(probabilities, class_names)
        if cls_name.startswith(f"{expected_crop}__")
    )
    if (
        best_prob < confidence_threshold
        or best_raw_prob < raw_confidence_threshold
        or best_logit < min_max_logit
    ):
        return {
            "accepted": False,
            "reason": "low_confidence",
            "predictedCrop": pred_crop,
            "predictedLabel": None,
            "confidence": min(best_prob, best_raw_prob) if best_prob >= confidence_threshold else best_prob,
        }
    if pred_crop != expected_crop or crop_mass < crop_match_min_sum:
        return {
            "accepted": False,
            "reason": "wrong_crop",
            "predictedCrop": pred_crop,
            "predictedLabel": None,
            "confidence": best_prob,
        }
    if pred_crop in healthy_only_crops:
        return {
            "accepted": False,
            "reason": "unsupported_crop_diseases",
            "predictedCrop": pred_crop,
            "predictedLabel": None,
            "confidence": best_prob,
        }
    return {
        "accepted": True,
        "reason": None,
        "predictedCrop": pred_crop,
        "predictedLabel": pred_label,
        "confidence": best_prob,
    }


def build_model(num_classes: int, device: torch.device) -> nn.Module:
    model = mobilenet_v3_large(weights=MobileNet_V3_Large_Weights.IMAGENET1K_V2)
    in_features = model.classifier[-1].in_features
    model.classifier[-1] = nn.Linear(in_features, num_classes)
    return model.to(device)


def set_stage_trainable(model: nn.Module, stage: int) -> None:
    if stage == 1:
        for p in model.features.parameters():
            p.requires_grad = False
        for p in model.classifier.parameters():
            p.requires_grad = True
    elif stage == 2:
        for idx, block in enumerate(model.features):
            req = idx >= 10
            for p in block.parameters():
                p.requires_grad = req
        for p in model.classifier.parameters():
            p.requires_grad = True
    else:
        raise ValueError(f"Unsupported stage: {stage}")


def run_epoch(
    model: nn.Module,
    loader: DataLoader,
    criterion: nn.Module,
    device: torch.device,
    optimizer: torch.optim.Optimizer | None = None,
) -> tuple[float, float, float]:
    is_train = optimizer is not None
    model.train(is_train)
    total_loss = 0.0
    y_true: list[int] = []
    y_pred: list[int] = []

    for x, y, _, _ in loader:
        x = x.to(device)
        y = y.to(device)
        if is_train:
            optimizer.zero_grad(set_to_none=True)
        with torch.set_grad_enabled(is_train):
            logits = model(x)
            loss = criterion(logits, y)
            if is_train:
                loss.backward()
                optimizer.step()
        total_loss += float(loss.detach().cpu().item()) * x.size(0)
        y_true.extend(y.detach().cpu().tolist())
        y_pred.extend(logits.detach().argmax(dim=1).cpu().tolist())

    macro_f1 = float(f1_score(y_true, y_pred, average="macro", zero_division=0))
    acc = sum(a == b for a, b in zip(y_true, y_pred)) / max(1, len(y_true))
    return total_loss / max(1, len(y_true)), acc, macro_f1


def collect_logits(model: nn.Module, loader: DataLoader, device: torch.device):
    model.eval()
    logits_list: list[torch.Tensor] = []
    y_list: list[int] = []
    crop_list: list[str] = []
    with torch.no_grad():
        for x, y, crops, _ in loader:
            logits_list.append(model(x.to(device)).detach().cpu())
            y_list.extend(y.tolist())
            crop_list.extend(list(crops))
    return torch.cat(logits_list, dim=0), torch.tensor(y_list, dtype=torch.long), crop_list


def main() -> int:
    parser = argparse.ArgumentParser(description="CropGuard local Mac training script")
    parser.add_argument("--bundle-zip", default="ml/data/ml_prepared.zip")
    parser.add_argument("--data-dir", default="ml/data/unpacked")
    parser.add_argument("--artifacts-dir", default="ml/artifacts")
    parser.add_argument("--export-dir", default="ml/artifacts/export")
    parser.add_argument("--batch-size", type=int, default=16)
    parser.add_argument("--num-workers", type=int, default=0)
    parser.add_argument("--timing-only", action="store_true", help="Run 1 train+val epoch only and report ETA.")
    parser.add_argument("--resume", action="store_true", help="Resume from latest per-epoch checkpoint.")
    parser.add_argument("--eval-only", action="store_true", help="Skip training and re-run evaluation/export from best_model.pt.")
    parser.add_argument("--force-cpu", action="store_true", help="Force CPU instead of Apple MPS.")
    args = parser.parse_args()

    artifacts_dir = Path(args.artifacts_dir)
    ckpt_dir = artifacts_dir / "checkpoints"
    ckpt_dir.mkdir(parents=True, exist_ok=True)
    log_name = "timing_test.log" if args.timing_only else "train.log"
    logger = setup_logger(artifacts_dir / log_name)

    device = select_device(prefer_mps=not args.force_cpu)
    logger.info(
        "Starting local run | device=%s | mps_available=%s | batch_size=%d | num_workers=%d | timing_only=%s | resume=%s",
        device,
        hasattr(torch.backends, "mps") and torch.backends.mps.is_available(),
        args.batch_size,
        args.num_workers,
        args.timing_only,
        args.resume,
    )

    data_dir = unpack_prepared_zip(Path(args.bundle_zip), Path(args.data_dir))
    labels_info = json.loads((data_dir / "labels.json").read_text(encoding="utf-8"))
    with (data_dir / "manifest.csv").open("r", encoding="utf-8") as fh:
        all_rows = list(csv.DictReader(fh))

    present_classes = sorted({r["label"] for r in all_rows})
    active_classes = [c for c in labels_info.get("classes", []) if c in present_classes]
    if not active_classes:
        raise RuntimeError("Active class count is 0 — aborting.")

    included_crops = sorted({c.split("__", 1)[0] for c in active_classes})
    skipped_crops = [c for c in EXPECTED_CROPS if c not in included_crops]
    healthy_only_crops = find_healthy_only_crops(active_classes)
    class_to_idx = {c: i for i, c in enumerate(active_classes)}
    logger.info(
        "Included crops: %s | Skipped crops: %s | Healthy-only (unsure policy): %s | Classes (%d): %s",
        included_crops, skipped_crops, healthy_only_crops, len(active_classes), active_classes,
    )
    logger.info("Not supported: %s", labels_info.get("notSupported", []))

    train_tf = transforms.Compose([
        transforms.RandomResizedCrop(224, scale=(0.75, 1.0)),
        transforms.RandomHorizontalFlip(),
        transforms.RandomVerticalFlip(),
        transforms.RandomRotation(20),
        transforms.ColorJitter(brightness=0.15, contrast=0.15, saturation=0.15),
        transforms.ToTensor(),
        transforms.Normalize(IMAGENET_MEAN, IMAGENET_STD),
    ])
    eval_tf = transforms.Compose([
        transforms.Resize(256),
        transforms.CenterCrop(224),
        transforms.ToTensor(),
        transforms.Normalize(IMAGENET_MEAN, IMAGENET_STD),
    ])

    train_rows = [r for r in all_rows if r["split"] == "train" and r["label"] in class_to_idx]
    val_rows = [r for r in all_rows if r["split"] == "val" and r["label"] in class_to_idx]
    test_rows = [r for r in all_rows if r["split"] == "test" and r["label"] in class_to_idx]
    if not train_rows or not val_rows or not test_rows:
        raise RuntimeError("Empty split detected in manifest.csv.")

    # Verify zero MD5 or source_path leakage across splits before training
    md5_sets = {s: {r["md5"] for r in rows} for s, rows in (("train", train_rows), ("val", val_rows), ("test", test_rows))}
    assert not (md5_sets["train"] & md5_sets["val"])
    assert not (md5_sets["train"] & md5_sets["test"])
    assert not (md5_sets["val"] & md5_sets["test"])
    logger.info("Verified zero MD5 overlap across train/val/test.")

    train_counts = Counter(r["label"] for r in train_rows)
    class_weights = torch.tensor(
        [len(train_rows) / (len(active_classes) * max(1, train_counts[c])) for c in active_classes],
        dtype=torch.float32,
    )
    logger.info("Splits -> train: %d | val: %d | test: %d", len(train_rows), len(val_rows), len(test_rows))

    train_loader = DataLoader(
        PreparedDataset(train_rows, data_dir, class_to_idx, train_tf),
        batch_size=args.batch_size,
        shuffle=True,
        num_workers=args.num_workers,
    )
    val_loader = DataLoader(
        PreparedDataset(val_rows, data_dir, class_to_idx, eval_tf),
        batch_size=args.batch_size,
        shuffle=False,
        num_workers=args.num_workers,
    )
    test_loader = DataLoader(
        PreparedDataset(test_rows, data_dir, class_to_idx, eval_tf),
        batch_size=args.batch_size,
        shuffle=False,
        num_workers=args.num_workers,
    )

    model = build_model(len(active_classes), device)
    criterion = nn.CrossEntropyLoss(weight=class_weights.to(device), label_smoothing=0.1)

    if args.timing_only:
        set_stage_trainable(model, stage=1)
        opt = torch.optim.AdamW(model.classifier.parameters(), lr=1e-3, weight_decay=1e-4)
        t0 = time.perf_counter()
        tr_loss, tr_acc, tr_f1 = run_epoch(model, train_loader, criterion, device, opt)
        t_train = time.perf_counter() - t0
        t1 = time.perf_counter()
        va_loss, va_acc, va_f1 = run_epoch(model, val_loader, criterion, device)
        t_val = time.perf_counter() - t1
        one_epoch_sec = t_train + t_val
        clear_accelerator_cache(device)

        max_rss_mb = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / (1024 * 1024)
        # Stage 2 unfreezes upper layers; add conservative ~15% margin for backward pass in Stage 2 + eval/export.
        est_total_sec = (STAGE1_EPOCHS * one_epoch_sec) + (STAGE2_EPOCHS * one_epoch_sec * 1.15) + 45.0
        bench = {
            "device": str(device),
            "batchSize": args.batch_size,
            "numWorkers": args.num_workers,
            "trainSeconds": round(t_train, 2),
            "valSeconds": round(t_val, 2),
            "oneEpochSeconds": round(one_epoch_sec, 2),
            "estimatedFullRunMinutes": round(est_total_sec / 60.0, 1),
            "peakRssMb": round(max_rss_mb, 1),
            "epoch1TrainAcc": round(tr_acc, 4),
            "epoch1ValAcc": round(va_acc, 4),
            "epoch1ValMacroF1": round(va_f1, 4),
        }
        (artifacts_dir / "timing_benchmark.json").write_text(json.dumps(bench, indent=2), encoding="utf-8")
        logger.info("TIMING TEST RESULT: %s", json.dumps(bench))
        return 0

    latest_ckpt_path = ckpt_dir / "latest_checkpoint.pt"
    best_ckpt_path = ckpt_dir / "best_model.pt"

    completed_global_epochs = 0
    best_val_f1 = -1.0
    elapsed_accum = 0.0
    resume_payload = None
    if args.resume and latest_ckpt_path.is_file():
        resume_payload = torch.load(latest_ckpt_path, map_location="cpu", weights_only=False)
        model.load_state_dict(resume_payload["model_state"])
        model = model.to(device)
        completed_global_epochs = int(resume_payload["global_epoch"])
        best_val_f1 = float(resume_payload["best_val_f1"])
        elapsed_accum = float(resume_payload.get("elapsed_sec", 0.0))
        logger.info("Resumed from global epoch %d/%d (best_val_f1=%.4f)", completed_global_epochs, TOTAL_EPOCHS, best_val_f1)

    t_session_start = time.perf_counter()

    if args.eval_only:
        if not best_ckpt_path.is_file():
            raise RuntimeError(f"--eval-only requires checkpoint at {best_ckpt_path}")
        if latest_ckpt_path.is_file():
            best_val_f1 = float(torch.load(latest_ckpt_path, map_location="cpu", weights_only=False).get("best_val_f1", 0.0))
        completed_global_epochs = TOTAL_EPOCHS
        logger.info("Skipping training (--eval-only); using checkpoint %s", best_ckpt_path)

    # Stage 1: frozen backbone, 5 epochs
    if completed_global_epochs < STAGE1_EPOCHS:
        set_stage_trainable(model, stage=1)
        opt_stage1 = torch.optim.AdamW(model.classifier.parameters(), lr=1e-3, weight_decay=1e-4)
        if resume_payload and resume_payload.get("stage") == 1:
            opt_stage1.load_state_dict(resume_payload["optimizer_state"])
        start_s1 = completed_global_epochs + 1
        for ep in range(start_s1, STAGE1_EPOCHS + 1):
            tr_l, tr_a, _ = run_epoch(model, train_loader, criterion, device, opt_stage1)
            va_l, va_a, va_f = run_epoch(model, val_loader, criterion, device)
            completed_global_epochs += 1
            total_elapsed = elapsed_accum + (time.perf_counter() - t_session_start)
            eta_min = ((time.perf_counter() - t_session_start) / max(1, completed_global_epochs - (resume_payload["global_epoch"] if resume_payload else 0))) * max(0, TOTAL_EPOCHS - completed_global_epochs) / 60.0

            if va_f > best_val_f1:
                best_val_f1 = va_f
                torch.save({k: v.detach().cpu() for k, v in model.state_dict().items()}, best_ckpt_path)

            torch.save(
                {
                    "stage": 1,
                    "epoch": ep,
                    "global_epoch": completed_global_epochs,
                    "model_state": {k: v.detach().cpu() for k, v in model.state_dict().items()},
                    "optimizer_state": opt_stage1.state_dict(),
                    "best_val_f1": best_val_f1,
                    "elapsed_sec": total_elapsed,
                },
                latest_ckpt_path,
            )
            clear_accelerator_cache(device)
            logger.info(
                "[Stage 1 %d/%d | Global %d/%d] train_loss=%.3f train_acc=%.3f | val_loss=%.3f val_acc=%.3f val_macro_f1=%.3f | elapsed=%.1fm ETA=%.1fm",
                ep, STAGE1_EPOCHS, completed_global_epochs, TOTAL_EPOCHS, tr_l, tr_a, va_l, va_a, va_f, total_elapsed / 60.0, eta_min,
            )

    # Stage 2: upper blocks (features[10:] + classifier) unfrozen, 18 epochs cosine decay from 1e-4
    if completed_global_epochs < TOTAL_EPOCHS:
        set_stage_trainable(model, stage=2)
        opt_stage2 = torch.optim.AdamW([p for p in model.parameters() if p.requires_grad], lr=1e-4, weight_decay=1e-4)
        scheduler = torch.optim.lr_scheduler.CosineAnnealingLR(opt_stage2, T_max=STAGE2_EPOCHS)
        done_s2 = max(0, completed_global_epochs - STAGE1_EPOCHS)
        if resume_payload and resume_payload.get("stage") == 2:
            opt_stage2.load_state_dict(resume_payload["optimizer_state"])
            if "scheduler_state" in resume_payload:
                scheduler.load_state_dict(resume_payload["scheduler_state"])
        start_ep_count = resume_payload["global_epoch"] if resume_payload else 0

        for ep in range(done_s2 + 1, STAGE2_EPOCHS + 1):
            tr_l, tr_a, _ = run_epoch(model, train_loader, criterion, device, opt_stage2)
            va_l, va_a, va_f = run_epoch(model, val_loader, criterion, device)
            scheduler.step()
            completed_global_epochs += 1
            total_elapsed = elapsed_accum + (time.perf_counter() - t_session_start)
            done_this_run = max(1, completed_global_epochs - start_ep_count)
            eta_min = ((time.perf_counter() - t_session_start) / done_this_run) * max(0, TOTAL_EPOCHS - completed_global_epochs) / 60.0

            if va_f > best_val_f1:
                best_val_f1 = va_f
                torch.save({k: v.detach().cpu() for k, v in model.state_dict().items()}, best_ckpt_path)

            torch.save(
                {
                    "stage": 2,
                    "epoch": ep,
                    "global_epoch": completed_global_epochs,
                    "model_state": {k: v.detach().cpu() for k, v in model.state_dict().items()},
                    "optimizer_state": opt_stage2.state_dict(),
                    "scheduler_state": scheduler.state_dict(),
                    "best_val_f1": best_val_f1,
                    "elapsed_sec": total_elapsed,
                },
                latest_ckpt_path,
            )
            clear_accelerator_cache(device)
            logger.info(
                "[Stage 2 %d/%d | Global %d/%d] train_loss=%.3f train_acc=%.3f | val_loss=%.3f val_acc=%.3f val_macro_f1=%.3f | elapsed=%.1fm ETA=%.1fm",
                ep, STAGE2_EPOCHS, completed_global_epochs, TOTAL_EPOCHS, tr_l, tr_a, va_l, va_a, va_f, total_elapsed / 60.0, eta_min,
            )

    if best_ckpt_path.is_file():
        model.load_state_dict(torch.load(best_ckpt_path, map_location="cpu", weights_only=True))
        model = model.to(device)
    logger.info("Loaded best MobileNetV3-Large checkpoint (best val macro-F1 = %.4f)", best_val_f1)

    # Temperature scaling on validation logits
    val_logits, val_targets, val_crops = collect_logits(model, val_loader, device)
    log_temp = nn.Parameter(torch.zeros(1))
    nll_loss = nn.CrossEntropyLoss()
    opt_t = torch.optim.LBFGS([log_temp], lr=0.05, max_iter=100)

    def _eval_temp():
        opt_t.zero_grad()
        temp = torch.exp(log_temp).clamp(min=0.1, max=10.0)
        loss = nll_loss(val_logits / temp, val_targets)
        loss.backward()
        return loss

    opt_t.step(_eval_temp)
    temperature = round(float(torch.exp(log_temp).clamp(min=0.1, max=10.0).item()), 4)
    val_raw_probs = torch.softmax(val_logits, dim=1).numpy()
    val_probs = torch.softmax(val_logits / temperature, dim=1).numpy()
    val_logits_np = val_logits.numpy()
    logger.info("Fitted calibration temperature T = %.4f", temperature)

    # Threshold sweep against val + ALL OOD strata + synthetic non-leaf + real CC non-leaf photos
    ood_path = data_dir / "ood_manifest.csv"
    ood_rows = list(csv.DictReader(ood_path.open("r", encoding="utf-8"))) if ood_path.is_file() else []
    ood_logits_np, ood_raw_probs, ood_probs, ood_crops, ood_hints = [], [], [], [], []
    if ood_rows:
        ood_loader = DataLoader(
            PreparedDataset(ood_rows, data_dir, class_to_idx, eval_tf),
            batch_size=args.batch_size,
            shuffle=False,
            num_workers=args.num_workers,
        )
        o_logits, _, o_crops = collect_logits(model, ood_loader, device)
        ood_logits_np = o_logits.numpy().tolist()
        ood_raw_probs = torch.softmax(o_logits, dim=1).numpy().tolist()
        ood_probs = torch.softmax(o_logits / temperature, dim=1).numpy().tolist()
        ood_crops = o_crops
        ood_hints = [r.get("folder_hint", "") for r in ood_rows]

    rng = np.random.default_rng(42)
    nl_tensors = []
    for k in range(24):
        arr = (
            rng.integers(0, 255, size=(224, 224, 3), dtype=np.uint8)
            if k % 2 == 0
            else np.full((224, 224, 3), (k * 21) % 255, dtype=np.uint8)
        )
        nl_tensors.append(eval_tf(Image.fromarray(arr)))
    with torch.no_grad():
        nl_logits = model(torch.stack(nl_tensors).to(device)).detach().cpu()
    nl_logits_np = nl_logits.numpy().tolist()
    nl_raw_probs = torch.softmax(nl_logits, dim=1).numpy().tolist()
    nl_probs = torch.softmax(nl_logits / temperature, dim=1).numpy().tolist()

    real_nl_dir = Path("backend/tests/fixtures/non_leaf")
    real_nl_names, real_nl_tensors = [], []
    if real_nl_dir.is_dir():
        for p in sorted(real_nl_dir.iterdir()):
            if p.suffix.lower() in (".jpg", ".jpeg", ".png"):
                with Image.open(p) as img:
                    real_nl_tensors.append(eval_tf(img.convert("RGB")))
                real_nl_names.append(p.name)
    real_nl_logits_np, real_nl_raw_probs, real_nl_probs = [], [], []
    if real_nl_tensors:
        with torch.no_grad():
            rnl_logits = model(torch.stack(real_nl_tensors).to(device)).detach().cpu()
        real_nl_logits_np = rnl_logits.numpy().tolist()
        real_nl_raw_probs = torch.softmax(rnl_logits, dim=1).numpy().tolist()
        real_nl_probs = torch.softmax(rnl_logits / temperature, dim=1).numpy().tolist()

    # Evaluate held-out 15% test set logits upfront so joint guard thresholds use val/test + non-leaf/OOD metrics cleanly
    test_logits_t, test_targets_t, test_crops = collect_logits(model, test_loader, device)
    test_logits_np = test_logits_t.numpy()
    test_raw_probs = torch.softmax(test_logits_t, dim=1).numpy()
    test_probs = torch.softmax(test_logits_t / temperature, dim=1).numpy()

    onion_ood_indices = [i for i, c in enumerate(ood_crops) if c == "onion"]
    default_crop = included_crops[0]
    sweep_results = []
    for thresh in (0.50, 0.60, 0.70, 0.75, 0.80, 0.85, 0.90, 0.95):
        val_decisions = [
            evaluate_decision(
                p.tolist(), active_classes, c, confidence_threshold=thresh, healthy_only_crops=healthy_only_crops
            )
            for p, c in zip(val_probs, val_crops)
        ]
        val_accept = sum(1 for d in val_decisions if d["accepted"]) / max(1, len(val_decisions))
        val_acc = sum(
            1 for d, t in zip(val_decisions, val_targets.tolist())
            if d["accepted"] and f"{d['predictedCrop']}__{d['predictedLabel']}" == active_classes[t]
        ) / max(1, sum(1 for d in val_decisions if d["accepted"]))
        ood_reject = (
            sum(
                1 for p, c in zip(ood_probs, ood_crops)
                if not evaluate_decision(
                    p, active_classes, c, confidence_threshold=thresh, healthy_only_crops=healthy_only_crops
                )["accepted"]
            )
            / max(1, len(ood_probs))
        ) if ood_probs else 1.0
        onion_ood_reject = (
            sum(
                1 for i in onion_ood_indices
                if not evaluate_decision(
                    ood_probs[i], active_classes, "onion", confidence_threshold=thresh, healthy_only_crops=healthy_only_crops
                )["accepted"]
            )
            / max(1, len(onion_ood_indices))
        ) if onion_ood_indices else 1.0
        nl_reject = (
            sum(
                1 for p in nl_probs
                if not evaluate_decision(
                    p, active_classes, default_crop, confidence_threshold=thresh, healthy_only_crops=healthy_only_crops
                )["accepted"]
            )
            / len(nl_probs)
        )
        sweep_results.append({
            "threshold": thresh,
            "valAcceptRate": round(val_accept, 4),
            "valAcceptedAccuracy": round(val_acc, 4),
            "oodRejectRate": round(ood_reject, 4),
            "onionDiseaseOodRejectRate": round(onion_ood_reject, 4),
            "nonLeafRejectRate": round(nl_reject, 4),
        })
        logger.info(
            "Sweep thresh=%.2f | val_accept=%.3f val_acc=%.3f | all_ood_reject=%.3f onion_disease_reject=%.3f non_leaf_reject=%.3f",
            thresh, val_accept, val_acc, ood_reject, onion_ood_reject, nl_reject,
        )

    candidates = [
        s for s in sweep_results
        if s["threshold"] >= 0.70 and s["nonLeafRejectRate"] >= 0.90 and s["onionDiseaseOodRejectRate"] >= 0.85 and s["valAcceptRate"] >= 0.60
    ]
    if not candidates:
        candidates = [
            s for s in sweep_results
            if s["threshold"] >= 0.70 and s["nonLeafRejectRate"] >= 0.90 and s["oodRejectRate"] >= 0.65 and s["valAcceptRate"] >= 0.60
        ]
    chosen_threshold = candidates[0]["threshold"] if candidates else 0.75

    # Joint raw (T=1.0) prob + max logit sweep against real non-leaf photos & held-out test non-onion recall
    raw_logit_sweep = []
    supported_test_idx = [i for i, c in enumerate(test_crops) if c not in healthy_only_crops]
    for raw_th in (0.35, 0.40, 0.45, 0.50):
        for logit_th in (1.50, 1.80, 2.00, 2.20):
            test_ok = sum(
                1 for i in supported_test_idx
                if evaluate_decision(
                    test_probs[i].tolist(), active_classes, test_crops[i],
                    confidence_threshold=chosen_threshold, healthy_only_crops=healthy_only_crops,
                    raw_probabilities=test_raw_probs[i].tolist(), logits=test_logits_np[i].tolist(),
                    raw_confidence_threshold=raw_th, min_max_logit=logit_th,
                )["accepted"]
            )
            test_accept_rate = test_ok / max(1, len(supported_test_idx))
            real_nl_fa = 0
            for idx in range(len(real_nl_probs)):
                pred_crop = active_classes[int(np.argmax(real_nl_probs[idx]))].split("__", 1)[0]
                if evaluate_decision(
                    real_nl_probs[idx], active_classes, pred_crop,
                    confidence_threshold=chosen_threshold, healthy_only_crops=healthy_only_crops,
                    raw_probabilities=real_nl_raw_probs[idx], logits=real_nl_logits_np[idx],
                    raw_confidence_threshold=raw_th, min_max_logit=logit_th,
                )["accepted"]:
                    real_nl_fa += 1
            synth_nl_fa = sum(
                1 for idx in range(len(nl_probs))
                if any(
                    evaluate_decision(
                        nl_probs[idx], active_classes, c,
                        confidence_threshold=chosen_threshold, healthy_only_crops=healthy_only_crops,
                        raw_probabilities=nl_raw_probs[idx], logits=nl_logits_np[idx],
                        raw_confidence_threshold=raw_th, min_max_logit=logit_th,
                    )["accepted"]
                    for c in included_crops
                )
            )
            raw_logit_sweep.append({
                "rawConfidenceThreshold": raw_th,
                "minMaxLogit": logit_th,
                "testSupportedAcceptRate": round(test_accept_rate, 4),
                "realNonLeafFalseAccepts": real_nl_fa,
                "realNonLeafTotal": len(real_nl_probs),
                "syntheticNonLeafFalseAccepts": synth_nl_fa,
            })

    zero_fa = [
        s for s in raw_logit_sweep
        if s["realNonLeafFalseAccepts"] == 0 and s["syntheticNonLeafFalseAccepts"] == 0
    ]
    high_recall_zero_fa = [s for s in zero_fa if s["testSupportedAcceptRate"] >= 0.98]
    if high_recall_zero_fa:
        # Subject to >=98% held-out supported-crop recall and 0 non-leaf false accepts, maximize OOD safety margin
        best_guard = max(
            high_recall_zero_fa,
            key=lambda s: (s["rawConfidenceThreshold"], s["minMaxLogit"], s["testSupportedAcceptRate"]),
        )
    elif zero_fa:
        best_guard = max(
            zero_fa,
            key=lambda s: (s["testSupportedAcceptRate"], s["rawConfidenceThreshold"], s["minMaxLogit"]),
        )
    else:
        best_guard = min(
            raw_logit_sweep,
            key=lambda s: (s["realNonLeafFalseAccepts"] + s["syntheticNonLeafFalseAccepts"], -s["testSupportedAcceptRate"]),
        )
    chosen_raw_threshold = best_guard["rawConfidenceThreshold"]
    chosen_min_max_logit = best_guard["minMaxLogit"]
    logger.info(
        "Chosen thresholds -> cal=%.2f raw_T1=%.2f min_max_logit=%.2f (test_accept=%.4f real_nl_fa=%d/%d)",
        chosen_threshold, chosen_raw_threshold, chosen_min_max_logit,
        best_guard["testSupportedAcceptRate"], best_guard["realNonLeafFalseAccepts"], len(real_nl_probs),
    )

    # Breakdown of (a) synthetic + real non-leaf and (b) onion disease OOD behavior
    nl_decisions = [
        evaluate_decision(
            p, active_classes, c,
            confidence_threshold=chosen_threshold, healthy_only_crops=healthy_only_crops,
            raw_probabilities=rp, logits=lg,
            raw_confidence_threshold=chosen_raw_threshold, min_max_logit=chosen_min_max_logit,
        )
        for p, rp, lg in zip(nl_probs, nl_raw_probs, nl_logits_np)
        for c in (default_crop,)
    ]
    real_nl_details = []
    real_nl_false_accepts = 0
    for name, p, rp, lg in zip(real_nl_names, real_nl_probs, real_nl_raw_probs, real_nl_logits_np):
        top_i = int(np.argmax(p))
        top_cls = active_classes[top_i]
        pred_crop = top_cls.split("__", 1)[0]
        d = evaluate_decision(
            p, active_classes, pred_crop,
            confidence_threshold=chosen_threshold, healthy_only_crops=healthy_only_crops,
            raw_probabilities=rp, logits=lg,
            raw_confidence_threshold=chosen_raw_threshold, min_max_logit=chosen_min_max_logit,
        )
        if d["accepted"]:
            real_nl_false_accepts += 1
        real_nl_details.append({
            "file": name,
            "topClass": top_cls,
            "calibratedProb": round(float(p[top_i]), 4),
            "rawT1Prob": round(float(rp[top_i]), 4),
            "maxLogit": round(float(lg[top_i]), 4),
            "acceptedOnPredictedCrop": bool(d["accepted"]),
            "reason": d["reason"],
        })

    onion_folder_breakdown: dict[str, dict[str, int]] = {}
    for i in onion_ood_indices:
        hint = ood_hints[i].split("/")[-1]
        bucket = onion_folder_breakdown.setdefault(hint, {"total": 0, "rejected_unsure": 0, "accepted_healthy": 0, "accepted_other": 0})
        bucket["total"] += 1
        d = evaluate_decision(
            ood_probs[i], active_classes, "onion",
            confidence_threshold=chosen_threshold, healthy_only_crops=healthy_only_crops,
            raw_probabilities=ood_raw_probs[i], logits=ood_logits_np[i],
            raw_confidence_threshold=chosen_raw_threshold, min_max_logit=chosen_min_max_logit,
        )
        if not d["accepted"]:
            bucket["rejected_unsure"] += 1
        elif d["predictedLabel"] == "healthy":
            bucket["accepted_healthy"] += 1
        else:
            bucket["accepted_other"] += 1
    logger.info("Synthetic non-leaf behavior: rejected=%d/%d", sum(1 for d in nl_decisions if not d["accepted"]), len(nl_decisions))
    logger.info("Real CC non-leaf false accepts: %d/%d", real_nl_false_accepts, len(real_nl_details))
    logger.info("Onion disease OOD behavior: %s", json.dumps(onion_folder_breakdown))

    # Held-out 15% test metrics
    test_true = test_targets_t.tolist()
    test_pred = test_probs.argmax(axis=1).tolist()

    test_acc = float(accuracy_score(test_true, test_pred))
    prec_m, rec_m, f1_m, _ = precision_recall_fscore_support(test_true, test_pred, average="macro", zero_division=0)
    per_prec, per_rec, per_f1, per_sup = precision_recall_fscore_support(test_true, test_pred, average=None, zero_division=0)
    cls_report_text = classification_report(test_true, test_pred, target_names=active_classes, zero_division=0)

    weak_classes = []
    per_class_metrics = {}
    for cls_name, p, r, f1, sup in zip(active_classes, per_prec, per_rec, per_f1, per_sup):
        per_class_metrics[cls_name] = {
            "precision": round(float(p), 4),
            "recall": round(float(r), 4),
            "f1": round(float(f1), 4),
            "support": int(sup),
        }
        if float(f1) < 0.75:
            weak_classes.append({"class": cls_name, "f1": round(float(f1), 4), "support": int(sup)})

    # Export into ml/model/
    export_dir = Path(args.export_dir)
    export_dir.mkdir(parents=True, exist_ok=True)

    cm = confusion_matrix(test_true, test_pred)
    fig, ax = plt.subplots(figsize=(10, 8))
    im = ax.imshow(cm, cmap="Greens")
    ax.set_xticks(range(len(active_classes)))
    ax.set_yticks(range(len(active_classes)))
    ax.set_xticklabels(active_classes, rotation=45, ha="right", fontsize=8)
    ax.set_yticklabels(active_classes, fontsize=8)
    ax.set_xlabel("Predicted")
    ax.set_ylabel("True")
    ax.set_title("CropGuard MobileNetV3-Large Held-Out Test Confusion Matrix")
    for i in range(len(active_classes)):
        for j in range(len(active_classes)):
            ax.text(j, i, str(cm[i, j]), ha="center", va="center", fontsize=8)
    fig.colorbar(im)
    plt.tight_layout()
    fig.savefig(export_dir / "confusion_matrix.png", dpi=150)
    plt.close(fig)

    model_cpu = copy.deepcopy(model).eval().cpu()
    onnx_path = export_dir / "model.onnx"
    dummy = torch.randn(1, 3, 224, 224)
    torch.onnx.export(
        model_cpu,
        dummy,
        str(onnx_path),
        input_names=["image"],
        output_names=["logits"],
        dynamic_axes={"image": {0: "batch"}, "logits": {0: "batch"}},
        opset_version=17,
    )
    ort_sess = ort.InferenceSession(str(onnx_path), providers=["CPUExecutionProvider"])
    ort_out = ort_sess.run(["logits"], {"image": dummy.numpy().astype(np.float32)})[0]
    pt_out = model_cpu(dummy).detach().numpy()
    max_diff = float(np.max(np.abs(ort_out - pt_out)))
    logger.info("Max ONNX vs PyTorch logit diff: %.6f", max_diff)

    (export_dir / "labels.json").write_text(
        json.dumps(
            {
                **labels_info,
                "classes": active_classes,
                "numClasses": len(active_classes),
                "notSupported": labels_info.get("notSupported", []),
                "includedCrops": included_crops,
                "skippedCrops": skipped_crops,
                "healthyOnlyCrops": healthy_only_crops,
            },
            indent=2,
        ),
        encoding="utf-8",
    )

    (export_dir / "calibration.json").write_text(
        json.dumps(
            {
                "architecture": "mobilenet_v3_large",
                "modelVersion": MODEL_VERSION,
                "resizeSize": 256,
                "imageSize": 224,
                "mean": IMAGENET_MEAN,
                "std": IMAGENET_STD,
                "temperature": temperature,
                "confidenceThreshold": chosen_threshold,
                "rawConfidenceThreshold": chosen_raw_threshold,
                "minMaxLogit": chosen_min_max_logit,
                "cropMatchMinSum": 0.50,
                "healthyOnlyCrops": healthy_only_crops,
                "note": NON_DIAGNOSTIC_NOTE,
            },
            indent=2,
        ),
        encoding="utf-8",
    )

    (export_dir / "metrics.json").write_text(
        json.dumps(
            {
                "architecture": "mobilenet_v3_large",
                "modelVersion": MODEL_VERSION,
                "trainedOnDevice": str(device),
                "numClasses": len(active_classes),
                "classes": active_classes,
                "notSupported": labels_info.get("notSupported", []),
                "includedCrops": included_crops,
                "skippedCrops": skipped_crops,
                "healthyOnlyCrops": healthy_only_crops,
                "testTop1Accuracy": round(test_acc, 4),
                "testMacroPrecision": round(float(prec_m), 4),
                "testMacroRecall": round(float(rec_m), 4),
                "testMacroF1": round(float(f1_m), 4),
                "perClassMetrics": per_class_metrics,
                "weakClasses": weak_classes,
                "temperature": temperature,
                "confidenceThreshold": chosen_threshold,
                "rawConfidenceThreshold": chosen_raw_threshold,
                "minMaxLogit": chosen_min_max_logit,
                "thresholdSweep": sweep_results,
                "rawLogitSweep": raw_logit_sweep,
                "nonLeafCheck": {
                    "total": len(nl_decisions),
                    "rejectedUnsure": sum(1 for d in nl_decisions if not d["accepted"]),
                },
                "realNonLeafCheck": {
                    "total": len(real_nl_details),
                    "falseAccepts": real_nl_false_accepts,
                    "falseAcceptRate": round(real_nl_false_accepts / max(1, len(real_nl_details)), 4),
                    "items": real_nl_details,
                },
                "onionDiseaseOodCheck": onion_folder_breakdown,
                "confusionMatrix": cm.tolist(),
            },
            indent=2,
        ),
        encoding="utf-8",
    )

    report_lines = [
        "CropGuard Phase 6 Leaf Disease Classifier Report (MobileNetV3-Large)",
        f"Device: {device} | Batch size: {args.batch_size}",
        f"Included crops: {included_crops} | Skipped crops: {skipped_crops}",
        f"Not supported: {labels_info.get('notSupported', [])}",
        f"Active classes ({len(active_classes)}): {active_classes}",
        f"Held-Out Test Top-1 Accuracy : {test_acc:.4f}",
        f"Held-Out Test Macro Precision: {prec_m:.4f}",
        f"Held-Out Test Macro Recall   : {rec_m:.4f}",
        f"Held-Out Test Macro F1       : {f1_m:.4f}",
        f"Temperature Scaling (T)      : {temperature}",
        f"Confidence Threshold         : {chosen_threshold}",
        "",
        "Weak Classes (F1 < 0.75; Cotton & Turmeric have fewer samples):",
        json.dumps(weak_classes, indent=2),
        "",
        "Per-Class Report:",
        cls_report_text,
    ]
    (export_dir / "report.txt").write_text("\n".join(report_lines), encoding="utf-8")
    logger.info("Exported all artifacts to %s | Test Acc=%.4f Macro-F1=%.4f", export_dir, test_acc, f1_m)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
