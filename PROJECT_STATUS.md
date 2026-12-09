# CropGuard — Project Status Report

Generated: 2026-12-09 (Updated after Phase A `rain_24h_mm` fixes & Phase B housekeeping commits)

---

## 1. Project Understanding

**CropGuard** (*Multi-Parameter Predictive Disease Detection System for Crops Using AI, Weather, Soil and Insect Data*) is a 4-student, second-year B.Tech IT system for farmers in Maharashtra, India covering Cotton, Onion, Turmeric, and Groundnut across 9 foliar/soil diseases.
It combines OpenWeatherMap current/48h forecasts, optional ESP32 soil moisture telemetry, manual Soil Health Card pH/N-P-K inputs, crop growth stage, farmer pest reports, and experimental CPU leaf photo screening inside a Python Risk Fusion Engine that outputs explainable Low/Medium/High scores before visible symptoms appear.
The platform spans a Flutter farmer app (English, Marathi, Hindi + TTS read-aloud), a Flutter admin web dashboard, a FastAPI + Firestore backend (Spark plan), and an ESP32 Arduino sketch.

---

## 2. What Is Done & Verified

### Implemented Modules & Key Files
- **Pure-Python Risk Fusion Engine (`backend/app/engine/`):**
  - [risk_engine.py](backend/app/engine/risk_engine.py), [crop_stage.py](backend/app/engine/crop_stage.py), [rule_loader.py](backend/app/engine/rule_loader.py), [csv_rules.py](backend/app/engine/csv_rules.py), [csv_actions.py](backend/app/engine/csv_actions.py).
  - Unrounded score classification (`< 40` Low, `40–<70` Medium, `>= 70` High), `< 50%` configured weight `insufficient_data` gate, exclusion of missing/unconfigured parameters, and zero framework/network imports.
- **FastAPI Backend (`backend/app/`):**
  - Entry & scheduler: [main.py](backend/app/main.py) (APScheduler periodic risk check job, CORS, `/api/v1/health`).
  - Config & storage: [config.py](backend/app/config.py), [firestore_repo.py](backend/app/db/firestore_repo.py), [image_store.py](backend/app/storage/image_store.py) (`LocalImageStore` behind `ImageStorageInterface`, avoiding paid Firebase Storage).
  - Auth & routers: [firebase_auth.py](backend/app/auth/firebase_auth.py) (Firebase ID token + admin claim + SHA-256 ESP32 device key), `routers/{users,farms,sensors,risk,leaf,rules,admin}.py`.
  - Services: [weather_service.py](backend/app/services/weather_service.py) (OpenWeatherMap temp/humidity/48h forecast + Open-Meteo trailing-24h UTC rain total `rain24hMm`, `0.01°` grid cache, `30m` TTL, `24h` stale limit), [soil_service.py](backend/app/services/soil_service.py) (`24h` moisture TTL, `30d` manual pH TTL), [assessment_service.py](backend/app/services/assessment_service.py), [alert_service.py](backend/app/services/alert_service.py), [fcm_service.py](backend/app/services/fcm_service.py) (verified-only high-risk push + `24h` cooldown), [leaf_inference.py](backend/app/services/leaf_inference.py) (CPU ONNX wrapper + magic-byte validation).
- **Farmer App (`app/`):**
  - Google Sign-In, farm creation, dashboard with separate weather (`Rain: unavailable` when `rain24hMm` is `null` in EN/MR/HI) and soil source/freshness display, manual soil pH (`0–14`) & simulated moisture toggle, explainable **Why this risk?** view, History with trend chart, Alerts, Settings (`EN`/`MR`/`HI` localizations), TTS read-aloud with Marathi/Hindi fallback card, Leaf Photo screening UI (**Experimental** & **Unsure** states + unsupported-crop notices), About & Privacy, and offline assessment caching (`shared_preferences`).
- **Admin Web Dashboard (`admin/`):**
  - Admin-claim gated Google Sign-In, Overview, Devices status, Analytics by crop/district, and Disease Rules editor with citations & `verified` flag.
- **ML Training & Experimental ONNX Model (`ml/`, `ml/model/`):**
  - [prepare_dataset.py](ml/prepare_dataset.py): selective original-image prep, `MD5` + `dHash` deduplication (`10,295 -> 9,359` unique + `2,703` OOD), zero-leakage `70/15/15` split (`ml/data/ml_prepared.zip`).
  - [train_local.py](ml/train_local.py): 23-epoch MobileNetV3-Large Apple MPS training + `--eval-only` calibration (`T = 0.25`, `confidenceThreshold = 0.70`, `rawConfidenceThreshold = 0.45`, `minMaxLogit = 2.00`, `healthyOnlyCrops = ["onion"]`), held-out test accuracy `0.9972`, macro-F1 `0.9984`.
  - Experimental ONNX artifacts copied into `ml/model/` (`model.onnx`, `model.onnx.data`, `labels.json`, `calibration.json`, gitignored) and wired into `LeafInferenceService`, with `0 / 14` false accepts on 14 CC-licensed non-leaf photos (`asphalt`, `brick_wall`, `concrete_wall`, `gravel_stones`, `hand`, `painted_plaster`, `soil_mud`, `terracotta_tile`, `wooden_plank`).
- **Firebase & Docs & Firmware Source (`firebase/`, `docs/`, `firmware/`):**
  - [firestore.rules](firebase/firestore.rules), [firestore.indexes.json](firebase/firestore.indexes.json), [security_rules.test.js](firebase/tests/security_rules.test.js).
  - [API_CONTRACT.md](docs/API_CONTRACT.md), [DATABASE_SCHEMA.md](docs/DATABASE_SCHEMA.md), [RULES_TO_RESEARCH.csv](docs/RULES_TO_RESEARCH.csv), [PREVENTIVE_ACTIONS_TO_RESEARCH.csv](docs/PREVENTIVE_ACTIONS_TO_RESEARCH.csv), [README.md](README.md).
  - Moisture-only ESP32 sketch [cropguard_esp32.ino](firmware/cropguard_esp32/cropguard_esp32.ino) + [firmware/README.md](firmware/README.md).

### Automated Test Runs Executed
- `backend/.venv/bin/pytest -q ml/tests backend/tests`: **80 passed, 0 failed, 0 skipped** (`73` backend + `7` ML; offline in-memory repo, `CROPGUARD_IGNORE_DOTENV=1`, mocked OpenWeatherMap/Open-Meteo/FCM, plus real CPU ONNX inference against `ml/model/model.onnx` and 14 CC-licensed non-leaf images).
- `cd app && flutter analyze && flutter test`: **0 analyze issues, 16 passed**
  *(Uses mocked HTTP client, fake auth, and fake TTS.)*
- `cd admin && flutter analyze && flutter test`: **0 analyze issues, 2 passed**
  *(Uses mocked HTTP client and fake auth.)*
- `cd firebase/tests && npm test` (Firestore Emulator): **4 passed, 0 failed, 0 skipped**

---

## 3. What Is Incomplete, Unverified, or Needs Cleanup

### Incomplete Agronomic Data (Critical Domain Gap)
- **All rules & actions are `verified: false`:** In [rules_template.json](backend/app/seed/rules_template.json), `9/9` diseases have `verified: false` (so every app screen shows `"Demo data, not farming advice"` and **0 high-risk FCM push alerts can fire**).
- **119 of 135 parameter rows unconfigured:** Only `air_temp_c` (`35`) and `air_humidity_pct` (`65`) are filled for 8 of 9 diseases (`16/135` rows); `turmeric__rhizome_rot` has `0/15` configured parameters (`insufficient_data`). Rainfall (`rain_24h_mm`, `forecast_rain_mm`), soil moisture, soil pH, N/P/K, crop stage, pests, and `leaf_disease_match` remain unconfigured.
- **29 preventive actions need human/native review:** All `29/29` EN/MR/HI rows in [PREVENTIVE_ACTIONS_TO_RESEARCH.csv](docs/PREVENTIVE_ACTIONS_TO_RESEARCH.csv) are populated and seeded with citations, but all `29` are `verified: false` (Onion MR/HI texts noted for native-speaker check).

### Code / Model / Documentation Drift & Completed Housekeeping
- **`TODO` / `FIXME` / empty stubs:** Zero `TODO`/`FIXME`/`UnimplementedError` markers in source code. The `pass` statements in [firestore_repo.py](backend/app/db/firestore_repo.py) (`DatabaseRepository` abstract base class) are intentionally implemented by `FirestoreRepository`; one intentional `pass` in [exceptions.py](backend/app/core/exceptions.py) and one in [csv_rules.py](backend/app/engine/csv_rules.py).
- **Housekeeping completed (Phase A & Phase B):** True trailing-24h Open-Meteo `rain24hMm` UTC window fixed and tested; Dashboard `Rain: unavailable` placeholder fixed; stray root `-p` and `ml.zip` deleted; `README.md`, `ml/README.md`, and `ml/train_colab.ipynb` synced with `ml/model/` and non-leaf guards; ONNX/guard code, docs, and status committed cleanly with `.gitignore` covering `.env`, `secrets.h`, `backend/secrets/`, `.venv/`, `node_modules/`, and `ml/model/*`.
- **Onion leaf AI limitation:** `onion__purple_blotch` (`18` images) and `onion__stemphylium_blight` (mixed label) are unsupported, so Onion leaf photos always return `"Unsure"` until a clean multi-class Onion disease dataset is collected (along with an explicit non-leaf background class).

### Unverified Live Integrations & Missing Tooling/Deployment
- **No ESP32 board test yet:** [firmware/cropguard_esp32/secrets.h](firmware/cropguard_esp32/secrets.h) is missing (must be copied from `secrets.h.example`), and `arduino-cli` is not installed on this Mac (`firmware/cropguard_esp32/cropguard_esp32.ino` has not been compiled, flashed, calibrated, or tested live against `POST /api/v1/sensors/ingest`).
- **No live Android device verification:** `adb` is not installed in PATH, no Android APK/bundle or real Android Google Sign-In / camera / GPS / Marathi TTS / real FCM push notification run has been verified (`flutter` web + widget tests only).
- **No live full-stack E2E smoke test after ONNX connection:** Running `uvicorn` + Flutter app + live OpenWeatherMap + Firestore + real smartphone leaf photos (`field` lighting/glare/crop foliage) end-to-end has not been tested together.
- **No production deployment setup:** No `Dockerfile`, reverse-proxy/HTTPS hosting config, CI workflow, or Firestore-hosted build output for `admin/` or `backend/` exists yet (runs on `127.0.0.1` / `0.0.0.0:8000` only). Also `firebase` CLI is only installed locally under `firebase/tests/node_modules/.bin/`, not globally in PATH.

---

## 4. Prioritized Remaining Work Plan

| Priority | Task | Size | Why / Notes |
|---:|---|---|---|
| 1 | **[Done]** Review & commit experimental ONNX + non-leaf guard work, fix `rain_24h_mm` Open-Meteo window & Dashboard null display, sync `README.md`/`ml/README.md`/`ml/train_colab.ipynb`, remove `-p`/`ml.zip` | **Small** | Completed across Phases A & B; working tree clean and all automated test suites verified passing. |
| 2 | **[Next]** Run a live end-to-end smoke test (Backend `uvicorn` + live/emulated Firestore + OpenWeatherMap + Chrome Farmer App + Admin App) | **Medium** | Confirms farm creation, reading ingest, live weather fetch/cache, risk assessment, History, and experimental leaf screening end to end. |
| 3 | **Verify & expand cited agronomic rules and preventive actions (including `turmeric__rhizome_rot`, rainfall, soil moisture/pH, pest/stage weights) and set `verified: true` after mentor/literature review** | **Medium** | Needed to remove the `"Demo data, not farming advice"` banner, score `turmeric__rhizome_rot` instead of `insufficient_data`, and enable high-risk FCM alerts (which are strictly gated on `verified: true`). |
| 4 | **Field-photo stress test of the Leaf CNN on real smartphone photos (Cotton, Turmeric, Groundnut + outdoor non-leaf backgrounds) and calibrate or tune if needed** | **Medium** | Public Mendeley `99.72%` accuracy does not measure real Maharashtra field lighting/backgrounds; verifies false-accept and rejection behavior on real phone cameras. |
| 5 | **ESP32 hardware provisioning, calibration, and live ingest verification (`secrets.h`, `curl` ingest check, Arduino flash, dry/wet probe calibration)** | **Medium** | Required if hardware telemetry is part of the final project demo (`arduino-cli`/Arduino IDE + ESP32 DevKit + capacitive probe needed). |
| 6 | **Android build & real-device test (install Android SDK `adb`, verify SHA-1 Google Sign-In, camera, GPS, offline cache, Marathi/Hindi TTS, and real FCM high-risk push)** | **Medium** | Brief targets Android-first farmers; web tests alone do not cover Android hardware permissions, TTS voices, or background FCM delivery. |
| 7 | **Deployment & submission packaging (backend `Dockerfile` + hosted HTTPS URL, Firebase Hosting deploy for `admin/`, clean `app` release build, viva Q&A / final cost & limitation metrics)** | **Large** | Only needed if deploying beyond local laptop Wi-Fi demo to a public cloud endpoint. |

### Recommended First Task
Task 1 (Housekeeping, `rain_24h_mm` trailing-24h window, and experimental ONNX integration) is **Done**. Proceed next with **Task 2** (**Medium**): end-to-end live/emulator backend + app smoke testing (`uvicorn` + Firestore), followed by Task 3 (verifying cited agronomic rules & preventive actions) and Task 4 (field-photo testing of the Leaf CNN).
