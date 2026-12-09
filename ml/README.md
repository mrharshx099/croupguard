# CropGuard Phase 6: Leaf Disease CNN (`ml/`)

MobileNetV3-Large (transfer learning, 224x224) foliar disease classification pipeline and CPU ONNX inference wrapper for **CropGuard**.

---

## 1. Datasets, Direct Links & Licences (CC BY 4.0 Attribution)

Only **original, unaugmented** public images from Mendeley Data were downloaded locally and deduplicated (`MD5` + perceptual `dHash`) before stratified `70/15/15` splitting into `ml/data/ml_prepared.zip` (`147.93 MB`):

| Crop | Dataset Title | Direct Link & DOI | Licence | Files Used & Class Handling |
|---|---|---|---|---|
| **Cotton** | Cotton Leaf Disease Dataset (Original + Augmented) | https://data.mendeley.com/datasets/t9hgvk2h9p/1 (`10.17632/t9hgvk2h9p.1`) | **CC BY 4.0** | `Cotton_Original_Dataset.zip` (`60.91 MB`) -> `cotton__healthy`, `cotton__bacterial_blight`, `cotton__alternaria_leaf_spot` (`Fusarium Wilt` and `Verticillium Wilt` routed to `ood_manifest.csv`; `Cotton_Augmented_Dataset.zip` skipped) |
| **Onion (COLD)** | Dataset of Chilli and Onion Plant Leaf Images (COLD, *Data in Brief* 54:110524, `PMC11170091`) | https://data.mendeley.com/datasets/7nxxn4gj5s/2 (`10.17632/7nxxn4gj5s.2`) | **CC BY 4.0** | `onion dataset resized.rar` (`16.35 MB`) -> `onion__healthy` (`426` unique). `purple blotch` (`18` images -> marked **not supported**), `Stemphylium leaf blight and collectrichum leaf blight` (`90` images, mixed pathogens -> marked **not supported**), and `Iris yellow virus` (`282` images) all routed to `ood_manifest.csv` (`resized_onion_raw.rar` contains unlabelled daily sequences `sample 1..7/day 2..12` and `augment.rar` is excluded). |
| **Turmeric** | Turmeric Plant Leaf Disease Dataset | https://data.mendeley.com/datasets/jtttfbx342/2 (`10.17632/jtttfbx342.2`) | **CC BY 4.0** | Original `blotch` (`238` files, `891.71 MB`) + `healthy` (`212` files, `870.06 MB`) only (~`1.64 GiB` selective; full dataset is `3.10 GiB`). `aphids_disease`, `leaf_spot`, and all `aug_*` folders skipped. `turmeric__rhizome_rot` marked **not supported** (soil-borne rhizome disease, not foliar). |
| **Groundnut** | Groundnut Leaf Dataset | https://data.mendeley.com/datasets/22p2vcbxfk/3 (`10.17632/22p2vcbxfk.3`) | **CC BY 4.0** | `Groundnut_Leaf_dataset.zip` (`117.03 MB`) -> `groundnut__healthy`, `groundnut__early_leaf_spot`, `groundnut__late_leaf_spot`, `groundnut__rust` (`early_rust_1` + `rust_1`; `nutrition_deficiency_1` routed to `ood_manifest.csv`) |

---

## 2. Prepared Dataset Summary (`ml/data/ml_prepared.zip`)

Built locally on your Mac (short edge resized to `256 px` JPEG, exact MD5 + near-duplicate dHash removed across the full pool prior to stratified splitting):

- **Total prepared bundle size:** `ml/data/ml_prepared.zip` (**`147.93 MB`**)
- **Deduplication:** `10,295` scanned target images -> **`9,359` unique** (`179` exact MD5 duplicates + `757` near-duplicate dHash images removed)
- **Split totals (`70 / 15 / 15` zero-leakage):** `train = 6,547`, `val = 1,406`, `test = 1,406`, plus **`2,703` OOD images**
- **10 Active Trained Classes:**
  - Cotton: `cotton__healthy` (`171`), `cotton__bacterial_blight` (`189`), `cotton__alternaria_leaf_spot` (`172`)
  - Onion: `onion__healthy` (`426`)
  - Turmeric: `turmeric__healthy` (`211`), `turmeric__leaf_blotch` (`233`)
  - Groundnut: `groundnut__healthy` (`1,784`), `groundnut__early_leaf_spot` (`1,584`), `groundnut__late_leaf_spot` (`1,770`), `groundnut__rust` (`2,819`)
- **3 Diseases Marked `"not supported"` (`labels.json` `notSupported`):**
  1. `onion__purple_blotch` (`too_few_images` — `18` images)
  2. `onion__stemphylium_blight` (`ambiguous_mixed_label` — combined Stemphylium + Colletotrichum folder)
  3. `turmeric__rhizome_rot` (`soil_borne_not_foliar`)

---

## 3. Exact Google Colab Training Steps

Because `data.mendeley.com` intermittently blocks Colab IPs with Cloudflare `403`, **`train_colab.ipynb` skips all Mendeley downloads** and trains directly from **`ml/data/ml_prepared.zip`**:

1. Open [ml/train_colab.ipynb](file:///Users/harshwardhantushardangat/Documents/EDI%20FINAL/ml/train_colab.ipynb) in Google Colab and select **`Runtime -> Change runtime type -> T4 GPU`**.
2. Run **Cell 1**: when prompted, upload the single file:
   ```text
   /Users/harshwardhantushardangat/Documents/EDI FINAL/ml/data/ml_prepared.zip
   ```
   *(You can also upload `ml_prepared.zip` beforehand to `/content/ml_prepared.zip` in the Colab Files sidebar.)*
3. Run **Cells 2–8 top to bottom**:
   - Cell 3 unzips `ml_prepared.zip`, prints included/skipped crops & the 10 active classes (stops with a clear error if active class count is `0`).
   - Cell 5 trains **MobileNetV3-Large** (Stage 1: `5` epochs frozen `lr=1e-3`, `label_smoothing=0.1`; Stage 2: `18` epochs `features[10:]` + classifier unfrozen, cosine decay `lr=1e-4`, class-weighted loss, train-only augmentations, elapsed/ETA prints).
   - Cells 6–8 fit temperature scaling (`T`), sweep rejection threshold on `val` + `OOD` + synthetic non-leaf images, evaluate the unseen `15%` test set, verify `model.onnx`, and package **`cropguard_leaf_model.zip`**.
4. Download **`cropguard_leaf_model.zip`** when Cell 8 finishes. It contains:
   - Required by backend in `ml/model/`: **`model.onnx`**, **`model.onnx.data`** *(if exported separately)*, **`labels.json`**, **`calibration.json`**
   - Evaluation outputs in `ml/artifacts/export/`: **`metrics.json`**, **`confusion_matrix.png`**, **`report.txt`**
5. If retraining in Colab, unzip `cropguard_leaf_model.zip` into **`ml/model/`** on your Mac (`ml/model/` is already populated from the local Apple MPS run via `ml/train_local.py`), install backend ONNX deps, and restart `uvicorn`:
   ```bash
   unzip ~/Downloads/cropguard_leaf_model.zip -d "/Users/harshwardhantushardangat/Documents/EDI FINAL/ml/model/"
   cd "/Users/harshwardhantushardangat/Documents/EDI FINAL/backend"
   uv pip install --python .venv/bin/python -r requirements.txt
   .venv/bin/uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
   ```

---

## 3B. Connected Experimental Model Summary (`ml/model/` via `ml/train_local.py`)

- **Training run:** 23 epochs MobileNetV3-Large on Apple MPS (`batch_size=16`, `best val macro-F1 = 0.9992`), exported cleanly to `ml/artifacts/export/` and copied to `ml/model/` (gitignored via `.gitignore`).
- **Held-out 15% test metrics (`1,406` images):** Top-1 Accuracy **`0.9972`**, Macro Precision **`0.9983`**, Macro Recall **`0.9985`**, Macro F1 **`0.9984`**.
- **Rejection & non-leaf guards (`calibration.json`):**
  - Calibrated temperature **`T = 0.25`** with **`confidenceThreshold = 0.70`**
  - Uncalibrated (`T = 1.0`) probability floor **`rawConfidenceThreshold = 0.45`** and logit floor **`minMaxLogit = 2.00`** (prevents `T = 0.25` from inflating weak non-leaf logits into confident predictions; retains **`98.66%`** supported-crop held-out test accept rate)
  - **`healthyOnlyCrops = ["onion"]`**: rejects Onion predictions as `unsure` (`unsupported_crop_diseases`), achieving **`389 / 389` (`100%`)** rejection on Onion OOD disease leaves instead of misclassifying them as `onion__healthy`
  - **Non-leaf verification:** **`0 / 14` (`0.00%`)** false accepts across 14 CC-licensed non-leaf photos (`backend/tests/fixtures/non_leaf/`) across all 4 farm crops and **`0 / 24`** on synthetic controls

---

## 4. Limitations

- **Small Cotton and Turmeric counts:** After deduplication, Cotton (`171–189` images/class) and Turmeric (`211–233` images/class) have ~7–15x fewer photos than Groundnut (`1,584–2,819`), which increases variance on real-world inputs despite high dataset-split accuracy.
- **Not-supported diseases & Onion unsure policy:** `onion__purple_blotch`, `onion__stemphylium_blight`, and `turmeric__rhizome_rot` are excluded from active prediction; because Onion has only `onion__healthy`, all Onion photos currently return **Unsure** rather than risking false-"healthy" results.
- **Field-photo domain shift (unverified):** Held-out dataset splits differ in camera distance, background clutter, and lighting from real smartphone photos in Maharashtra fields.
- **Experimental screening only:** Accepted predictions display **Experimental**, confidence, and a non-diagnostic advisory note; leaf predictions do not alter the rule-based risk score.

---

## 5. Viva Q&A (Model & Pipeline)

**Q1. Why did you choose MobileNetV3-Large over heavier models or training from scratch?**
MobileNetV3-Large uses depthwise separable convolutions and squeeze-and-excitation blocks pretrained on ImageNet-1K (`~5.4M` parameters). Training from scratch would overfit badly on our smaller Cotton and Turmeric classes, whereas 2-stage transfer learning converges quickly and exports to CPU ONNX (`model.onnx`) without needing a GPU in production.

**Q2. Why remove MD5 and dHash duplicates and mark 3 diseases "not supported"?**
Deduplicating before the `70/15/15` split prevents identical or near-identical burst photos from appearing in both train and test. Marking Onion Purple Blotch (`18` images — statistically too small for deep learning), Onion `Stemphylium + Collectrichum` (ambiguous mixed pathogens), and Turmeric Rhizome Rot (underground rhizome disease) as `not supported` — and putting Onion in `healthyOnlyCrops` (`unsure`) — prevents false-"healthy" alerts instead of faking accuracy.

**Q3. How do temperature scaling, the `T=1.0`/logit non-leaf guard, and wrong-crop rejection work?**
Softmax with temperature (`T = 0.25`) restores Groundnut's weighted-loss confidence, but a low temperature also amplifies small noise logits on non-leaf photos. Therefore `LeafInferenceService` requires **all three** signals before accepting a prediction: calibrated probability `>= 0.70`, uncalibrated (`T = 1.0`) probability `>= 0.45`, and max raw logit `>= 2.00`, plus crop matching (`wrong_crop`) and checking `healthyOnlyCrops` (`unsupported_crop_diseases`). Any failure returns **Unsure** without affecting risk scores.
