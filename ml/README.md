# CropGuard Phase 6: Leaf Disease CNN (`ml/`)

MobileNetV3-Large (transfer learning, 224x224) foliar disease classification pipeline and CPU ONNX inference artifacts for **CropGuard**.

---

## 1. Dataset Sources & Licences (CC BY 4.0 Attribution)

Only **original, unaugmented** public images from Mendeley Data are used for splitting and training:

| Crop | Mendeley DOI | Licence | Selective Download Used | Target Classes & Handling |
|---|---|---|---|---|
| **Cotton** | `10.17632/t9hgvk2h9p.1` | CC BY 4.0 | `Cotton_Original_Dataset.zip` (`60.91 MB`) | `cotton__healthy`, `cotton__bacterial_blight`, `cotton__alternaria_leaf_spot` (Fusarium/Verticillium/other classes routed to `ood`; `Cotton_Augmented_Dataset.zip` skipped) |
| **Onion (COLD)** | `10.17632/7nxxn4gj5s.2` (paper: *Data in Brief* 54:110524 / `PMC11170091`) | CC BY 4.0 | `resized_onion_raw.rar` (`62.58 MB`) | `onion__healthy`, `onion__purple_blotch`, and optionally `onion__stemphylium_blight` (`Iris yellow virus` routed to `ood`; `augment.rar` skipped; see Onion check below) |
| **Turmeric** | `10.17632/jtttfbx342.2` | CC BY 4.0 | Selective original `blotch` (`891.71 MB`) + `healthy` (`870.06 MB`) only (`~1.76 GB` total; full dataset is `3.33 GB`) | `turmeric__leaf_blotch`, `turmeric__healthy` (`aphids_disease`, `leaf_spot`, and all `aug_*` folders skipped; `turmeric__rhizome_rot` excluded because it is not a foliar disease) |
| **Groundnut** | `10.17632/22p2vcbxfk.3` | CC BY 4.0 | `Groundnut_Leaf_dataset.zip` (`117.03 MB`) | `groundnut__healthy`, `groundnut__early_leaf_spot`, `groundnut__late_leaf_spot`, `groundnut__rust` (`nutrition_deficiency` routed to `ood`) |

### Onion `"Leaf Blight"` Rule (11 vs 12 Classes)

The COLD paper (`PMC11170091`) mentions both *Stemphylium leaf blight* and *Colletotrichum leaf blight*, while Mendeley (`10.17632/7nxxn4gj5s.2`) omits folder-level labels:
- If an extracted folder is explicitly named `Stemphylium`, it maps to `onion__stemphylium_blight` (`12` active classes).
- If the folder is only named `Leaf Blight` (ambiguous), `prepare_dataset.py` **does not** label it `onion__stemphylium_blight` by default; it trains on `onion__purple_blotch` + `onion__healthy` only (`11` active classes) and places `Leaf Blight` in `ood_manifest.csv` for rejection calibration unless you inspect the sample images in Colab and set `CONFIRM_ONION_LEAF_BLIGHT = True` (`--confirm-onion-leaf-blight`).

---

## 2. Running `ml/train_colab.ipynb` in Google Colab

1. Upload or clone the repository into `/content/cropguard` on a Google Colab **T4 GPU** runtime (`Runtime -> Change runtime type -> T4 GPU`). No Google Drive mount or private credentials are required.
2. Run **Cell 1 & Cell 2** to install `unrar` and `ml/requirements-ml.txt`.
3. Run **Cell 3** to download only `resized_onion_raw.rar` (`62.58 MB`), print exact Onion folder counts, and view 6 sample photos per class. Leave `CONFIRM_ONION_LEAF_BLIGHT = False` unless you confirm the `Leaf Blight` samples are Stemphylium blight.
4. Run **Cells 4–9** top to bottom:
   - Downloads the remaining selective archives (`< 2.0 GiB` cap enforced), deduplicates exact (**MD5**) and near-duplicate (**perceptual dHash**) images, and creates a stratified `70/15/15` split (`manifest.csv`, `class_counts.json`, dynamic `labels.json`).
   - Trains **MobileNetV3-Large** (224x224, Stage 1: 5 epochs frozen backbone `lr=1e-3`, `label_smoothing=0.1`; Stage 2: 18 epochs upper blocks `features[10:]` unfrozen, cosine decay `lr=1e-4`, class-weighted loss, train-only augmentations, checkpointing on best validation macro-F1).
   - Fits temperature scaling (`T`) on validation logits, sweeps rejection threshold on validation + OOD + synthetic non-leaf images, evaluates the held-out 15% test set (`metrics.json`, `confusion_matrix.png`, `report.txt`), and exports `model.onnx`.
5. Download the generated `cropguard_leaf_model.zip` archive.

---

## 3. Deploying Model Artifacts to Backend

The backend expects CPU inference artifacts in `LEAF_MODEL_DIR` (defaults to `../ml/model`, i.e., `ml/model/` relative to repo root):

```bash
# 1. Unzip downloaded model bundle into ml/model/
unzip cropguard_leaf_model.zip -d ml/model/

# 2. Ensure backend CPU inference dependencies are installed
cd backend
.venv/bin/pip install -r requirements.txt

# 3. Restart uvicorn
.venv/bin/uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

Required files inside `ml/model/`: `model.onnx`, `labels.json`, `calibration.json` (plus `metrics.json`, `confusion_matrix.png`, `report.txt` for records). When those files are absent, `/farms/{farmId}/leaf-analyze` safely falls back to the `"Coming soon"` response.

---

## 4. Limitations

- **Small Cotton and Turmeric sample counts**: Once pre-augmented copies and duplicates are removed, Cotton and Turmeric have fewer original photos than Groundnut, which can yield lower per-class F1 on those classes.
- **Field-photo domain shift**: Public dataset photos often have cleaner lighting, angles, or backgrounds than handheld smartphone shots in Maharashtra fields, shadows, or dusty leaves.
- **No Turmeric Rhizome Rot coverage**: `turmeric__rhizome_rot` affects underground rhizomes/collar tissues and cannot be classified from a leaf photo.
- **Onion `Leaf Blight` ambiguity**: Until manually verified or supported by confirmed field labels, Stemphylium blight may be excluded from active leaf classes (`11`-class mode).
- **Screening suggestion only**: Even high-confidence accepted predictions carry a confidence score and non-diagnostic note; they supplement weather/soil rules and never replace an agricultural officer.

---

## 5. Viva Q&A (Model & Pipeline)

**Q1. Why did you choose MobileNetV3-Large over heavier models or training from scratch?**
MobileNetV3-Large uses depthwise separable convolutions and squeeze-and-excitation blocks pretrained on ImageNet-1K (`~5.4M` parameters). Training from scratch would overfit badly on our small agricultural classes, whereas transfer learning in 2 stages adapts high-level leaf texture features quickly and exports cleanly to ONNX for fast CPU inference without a GPU server.

**Q2. Why remove MD5 and dHash duplicates and ignore Mendeley's pre-augmented folders?**
If burst photos or augmented variants of the same leaf land in both `train` and `test`, test accuracy is artificially inflated (data leakage). Hashing before splitting and augmenting *only* inside the training DataLoader guarantees honest evaluation on unseen leaves.

**Q3. Why use class weights and label smoothing (`0.1`) during training?**
Field disease datasets are imbalanced (Groundnut has many more photos than Cotton). Inverse-frequency class weights prevent the loss from ignoring minority classes, while label smoothing discourages overconfident `0.999` logits on visually noisy leaf lesions.

**Q4. How do temperature scaling and OOD / wrong-crop rejection work at inference?**
Neural networks are often overconfident. We optimize a single temperature `T` on the validation set (`logits / T`) so softmax probabilities align better with real accuracy, then reject below `confidenceThreshold` (`low_confidence`) or when the predicted crop disagrees with the registered farm crop (`wrong_crop`) instead of guessing.

**Q5. How do the backend and Flutter app handle missing model files or 11 vs 12 classes?**
[leaf_inference.py](file:///Users/harshwardhantushardangat/Documents/EDI%20FINAL/backend/app/services/leaf_inference.py) checks `ml/model/` at runtime: if `model.onnx`, `labels.json`, or `calibration.json` are missing, it returns `ml_model_not_trained_yet` and the app shows `"Coming soon"`. When deployed, class names are read dynamically from `labels.json`, so both 11-class and 12-class exports work without code changes.
