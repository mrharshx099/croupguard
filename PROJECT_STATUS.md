# CropGuard — Project Status Report

Generated: 2026-12-09 (Updated after MASTER PROMPT Parts 1–8)

---

## 1. 8-Phase Progress & Overall Completion Percentage

Calculation method: equal average across the **8 project phases** defined in the project brief:

| Phase | Scope | Status | Completion % | Honest Basis / Deductions |
| :--- | :--- | :--- | :---: | :--- |
| **Phase 1** | Setup, schema, API contract | **Done & Verified** | **100%** | `API_CONTRACT.md`, `DATABASE_SCHEMA.md`, `firestore.rules`, `firestore.indexes.json`, Git + `.gitignore`, `RUN_DEMO.md`, `HARDWARE_SETUP.md`, `DEPLOY.md` complete; 0 secrets tracked. |
| **Phase 2** | Risk engine and rules, with tests | **Partial (Core Verified; Rules Unverified)** | **85%** | Pure-Python `RiskFusionEngine` & CSV tooling tested & complete; `8/9` diseases have cited `air_temp_c`/`air_humidity_pct` (`35/65`) + `29` cited actions seeded. Deduct `15%`: `9/9` rules & `29/29` actions are `verified: false`, `turmeric__rhizome_rot` has `0` configured params, non-weather params empty. |
| **Phase 3** | Backend, Firebase, auth, weather | **Done & Tested (Emulator/Mocked)** | **95%** | FastAPI API, `firebase_app.py` anonymous emulator creds, OWM + Open-Meteo trailing-24h rain (`None` on failure) + `24h` stale cache + `24h` moisture / `30d` pH expiry, local API benchmark & Firebase security tests passing. Deduct `5%`: live cloud production run pending. |
| **Phase 4** | Farmer app connected to backend | **Done on Web/Tests (Android Device Pending)** | **90%** | Google Sign-In, farm setup, Dashboard (`Rain: unavailable`), Manual pH + Simulated Moisture, Why-Risk EN/MR/HI + TTS fallback, History chart, LeafPhoto (`Experimental, not a confirmed diagnosis`), offline cache, About & Privacy tested. Deduct `10%`: physical Android APK/camera/GPS/TTS/FCM not tested. |
| **Phase 5** | ESP32 firmware & live sensor data | **Code Ready (Hardware Unverified)** | **55%** | Moisture-only `cropguard_esp32.ino`, `/sensors/ingest`, `secrets.h.example`, `firmware/README.md`, `HARDWARE_SETUP.md` ready (`0` test devices left in DB). Deduct `45%`: `arduino-cli` not installed; board not flashed, calibrated, or tested live. |
| **Phase 6** | Dataset, model training, image analysis | **Experimental ONNX Wired** | **85%** | Zero-leakage prep (`9,359` unique + `2,703` OOD), MobileNetV3-Large MPS training (`99.72%` held-out acc, `0.9984` macro-F1), CPU ONNX inference + non-leaf guards (`0/14` CC false-accepts), `onion` locked to `unsure`. Deduct `15%`: Onion disease/rhizome rot unsupported, small Cotton/Turmeric counts, real field photos untested. |
| **Phase 7** | Notifications & admin dashboard | **Done in Code/Tests (Live Push Pending)** | **85%** | `APScheduler` + verified-only `24h` FCM push + offline `simulate_alert.py` proof; Admin Web Dashboard (role gate, Overview, Devices, Analytics, Rules Editor + pre-save unit-mismatch warnings + widget tests). Deduct `15%`: real Android push & live admin/rule verification pending. |
| **Phase 8** | Deployment prep, benchmarks, evaluation & docs | **Docs & Local Benchmark Complete** | **80%** | `README.md`, Viva Q&A, `DEPLOY.md`, Stage 1 `PEST_PREDICTION_STAGE1.md`, `PHASE8_BOM_COSTS_AND_EVALUATION.md` (BOM/cloud estimates + local emulator `p50/p95` latencies + blank farmer evaluation form). Deduct `20%`: cloud deployment intentionally not executed & farmer evaluation not measured (`Not measured`). |

$$\text{Overall Project Completion} = \frac{100 + 85 + 95 + 90 + 55 + 85 + 85 + 80}{8} = \frac{675}{8} = \mathbf{84.4\%}$$

---

## 2. What Is Done & Verified in Latest Run

- **Stage 1 Pest Prediction Research & Proposal (`STOPPED` awaiting approval):** [docs/PEST_PREDICTION_STAGE1.md](docs/PEST_PREDICTION_STAGE1.md) (ICAR-DOGR, ICAR IJPP, ICAR-CICR, TNAU, PMC peer-reviewed citations; empty values where sources lack numeric cutoffs; architecture proposal reusing `RiskFusionEngine`).
- **Offline Verified-Alert Proof:** [backend/scripts/simulate_alert.py](backend/scripts/simulate_alert.py) + [test_simulate_alert.py](backend/tests/test_simulate_alert.py) proving `onion__purple_blotch` (`28 C`, `88%` RH -> `100.0 high`, `alertWouldBeCreated=true`, `fcmPushWouldBeSent=true`, `secondCheckWithin24hAlertsTriggered=0`) without mutating Firestore.
- **Bug Fixes:**
  - [firebase_app.py](backend/app/db/firebase_app.py) uses anonymous emulator credentials when `FIRESTORE_EMULATOR_HOST` is set (`GOOGLE_APPLICATION_CREDENTIALS` no longer required for local emulator runs).
  - [admin_shell.dart](admin/lib/screens/admin_shell.dart) displays parameter units next to names (`rain_24h_mm (mm)`, `air_humidity_pct (%)`) and warns before saving unit-mismatched bounds.
  - [app_en.arb](app/lib/l10n/app_en.arb), [app_mr.arb](app/lib/l10n/app_mr.arb), [app_hi.arb](app/lib/l10n/app_hi.arb) explicitly state `"Experimental, not a confirmed diagnosis"` (`प्रायोगिक, पक्के निदान नाही` / `प्रायोगिक, पक्का निदान नहीं`).
- **Phase 8 Deliverables:**
  - [docs/PHASE8_BOM_COSTS_AND_EVALUATION.md](docs/PHASE8_BOM_COSTS_AND_EVALUATION.md): BOM & Cloud cost estimates (`2026-12-09`), real local emulator TCP loopback `p50`/`p95` benchmark results (`GET /health`: `p50 0.54 ms / p95 0.64 ms`; `POST /readings/manual`: `p50 4.35 ms / p95 4.75 ms`; `POST /assess`: `p50 16.29 ms / p95 19.90 ms`), and blank 10-item farmer evaluation template (`Not measured`).
  - [DEPLOY.md](DEPLOY.md): Render (recommended for student demo), Railway, and Cloud Run setup + `ImageStorageInterface` swap guidance (`LocalImageStore` -> Cloudflare R2/S3/GCS).

---

## 3. Remaining Human / Live-Hardware Work (Not Automated)

1. Review cited rule URLs and mark verified rules/actions `verified: true` in the Admin Dashboard (starting with `onion__purple_blotch` temp/humidity).
2. Review/approve Stage 1 [docs/PEST_PREDICTION_STAGE1.md](docs/PEST_PREDICTION_STAGE1.md) before Stage 2 implementation.
3. Field-test real Android phone build (camera leaf photos on farm plants & outdoor non-leaf backgrounds, Marathi/Hindi TTS voice check, and real FCM push notification).
4. Compile, flash, and wet/dry-calibrate physical ESP32 (`cropguard_esp32.ino`), or revoke unused test device records.
5. Conduct real farmer evaluations using [docs/PHASE8_BOM_COSTS_AND_EVALUATION.md](docs/PHASE8_BOM_COSTS_AND_EVALUATION.md) (`Not measured`).
6. Deploy backend and web dashboard following [DEPLOY.md](DEPLOY.md) when ready for public URL hosting.
