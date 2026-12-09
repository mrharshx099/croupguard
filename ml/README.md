# CropGuard ML Pipeline (`ml/`)

Phase 6 leaf disease classification pipeline using **MobileNetV3-Large** (single-model plan, transfer learning from ImageNet-1K).

## Files

- `prepare_dataset.py` — Mendeley API size inspector, `< 2.0 GB` selective downloader/extractor, exact (`SHA-256`) + perceptual (`dHash`) deduplicator, zero-leakage stratified `70% / 15% / 15%` splitter, and shared confidence/crop-mismatch rejection helper.
- `cropguard_mobilenetv3_colab.ipynb` — Google Colab (T4 GPU) training, held-out evaluation (`Accuracy`, `Macro Precision/Recall/F1`, `12x12` Confusion Matrix), threshold calibration, and `.pt`/`.onnx` export notebook.
- `requirements-ml.txt` — Python dependencies for Colab training and export.
- `tests/test_prepare_dataset.py` — Fast unit tests verifying the `2.0 GB` cap, Onion `Leaf Blight` confirmation guard, deduplication, zero-leakage split, and notebook syntax.

## Dataset Size Guard (< 2.0 GB)

Checked Mendeley public API sizes before downloading:
- **Cotton** (`10.17632/t9hgvk2h9p.1`, CC BY 4.0): `Cotton_Original_Dataset.zip` (`58.09 MB`; pre-augmented `343.82 MB` excluded)
- **Onion** (`10.17632/7nxxn4gj5s.2`, CC BY 4.0): `resized_onion_raw.rar` (`59.68 MB`; pre-augmented `34.19 MB` excluded)
- **Groundnut** (`10.17632/22p2vcbxfk.3`, CC BY 4.0): `Groundnut_Leaf_dataset.zip` (`111.91 MB`)
- **Turmeric** (`10.17632/jtttfbx342.2`, CC BY 4.0): Full dataset is `3,174.89 MB` (`3.10 GB`, **over 2 GB**). `prepare_dataset.py` selectively fetches **only** original `blotch` (`850.40 MB`) and `healthy` (`829.75 MB`) images (`~1.68 GB` combined), keeping total downloads at `~1.91 GB` (`< 2.0 GB`).

## Onion `Leaf Blight` Check (Condition 2)

In *Data in Brief* Vol. 54, Article `110524` (`10.1016/j.dib.2024.110524`), Table 1 lists `1,217` images as `Leaf Blight (Stemphylium leaf blight)`, whereas a summary sentence in the paper also mentions *Colletotrichum leaf blight*. `prepare_dataset.py` refuses to silently label Onion `Leaf Blight` as `onion__stemphylium_blight` unless `--confirm-onion-leaf-blight` is explicitly passed after visually inspecting the extracted images in Colab.

## Quick Local Verification (No Dataset Download)

```bash
backend/.venv/bin/pytest -v ml/tests
```

## Google Colab Run Order

1. Upload or clone the repository into `/content/cropguard` on a Colab GPU runtime (`T4`).
2. Run Cells 1–5 of `ml/cropguard_mobilenetv3_colab.ipynb` to install `unrar` + requirements, verify sizes (`< 2.0 GB`), extract files, and inspect extracted Onion `Leaf Blight` sample photos.
3. Set `CONFIRM_ONION_LEAF_BLIGHT = True` if the samples show Stemphylium blight, then run Cells 6–11.
4. Share the generated `ml/artifacts/eval_metrics.json` and confusion matrix before wiring inference into `backend/app/routers/leaf.py`.

