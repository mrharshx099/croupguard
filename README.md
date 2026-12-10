# CropGuard

**Multi-Parameter Predictive Disease Detection System for Crops Using AI, Weather, Soil and Insect Data**

A second-year B.Tech IT semester project (team of 4) built for farmers in **Maharashtra, India**, providing an explainable early-warning risk score *before* visible symptoms appear.

- **Supported Crops & Diseases (9 total):**
  - **Cotton:** Bacterial Blight, Alternaria Leaf Spot
  - **Onion:** Purple Blotch, Stemphylium Blight
  - **Turmeric:** Leaf Blotch, Rhizome Rot
  - **Groundnut:** Early Leaf Spot (Tikka), Late Leaf Spot (Tikka), Rust
- **Project Status:**
  - **Implemented & Unit-Tested:** Python FastAPI backend (`backend/`), pure-Python Risk Fusion Engine (`backend/app/engine/`), CSV rule/action importers (`backend/scripts/`), deployed Firestore rules & single-field indexes (`firebase/`), Flutter Farmer App (`app/` — EN / MR / HI + TTS + Experimental/Unsure Leaf Screening UI), Flutter Admin Web Dashboard (`admin/` — admin-claim gated), APScheduler/FCM push service (`backend/app/services/fcm_service.py`), ESP32 moisture-only Arduino sketch (`firmware/`), and Phase 6 dataset prep + local MobileNetV3-Large MPS training + CPU ONNX inference (`ml/`, `ml/model/`, `backend/app/services/leaf_inference.py`).
  - **Connected Experimentally / Pending Live Field & Hardware Verification:** `ml/model/` is populated with the locally trained MobileNetV3-Large ONNX artifacts (`model.onnx`, `model.onnx.data`, `labels.json`, `calibration.json`), marked **Experimental** in `/leaf-analyze` and the Farmer App (`healthyOnlyCrops: ["onion"]` and non-leaf `raw >= 0.45` / `max_logit >= 2.00` return **Unsure**; fallback `"Coming soon"` only if `ml/model/` is absent). Real Maharashtra field smartphone photos, physical ESP32 hardware calibration, live Android FCM push delivery (`verified: false` on all current rules), and cloud server deployment remain pending.

---

## 1. Architecture Diagram (Text)

```text
+----------------------------------+        +-----------------------------------+
|      Farmer App (Flutter)        |        |     ESP32 Moisture Sensor Node    |
|  app/ (Android Web/Mobile)       |        |  firmware/cropguard_esp32/        |
|                                  |        |                                   |
| - Google Sign-In (Firebase Auth) |        | - Capacitive Moisture (GPIO 34)   |
| - EN / MR / HI UI + TTS          |        | - NTP UTC Sync (pool.ntp.org)     |
| - Manual Soil pH (0-14, 30d TTL) |        | - POST /sensors/ingest every 30s  |
| - Simulated Moisture Mode        |        |   with X-Device-Id / X-Device-Key |
| - Leaf Photo Upload              |        +-----------------+-----------------+
+----------------+-----------------+                          |
                 | HTTPS / JSON + Firebase ID Token           | HTTP POST (LAN IP)
                 v                                            v
+-------------------------------------------------------------------------------+
|                     Python 3.12 FastAPI Backend (backend/)                    |
|                                                                               |
|  - Auth Middleware (Firebase ID Token + Device Key SHA-256 verification)       |
|  - WeatherService  <---> OpenWeatherMap Current + 48h Forecast API            |
|  - SoilService     (merges latest moisture <=24h & latest pH <=30d)           |
|  - Pure Python RiskFusionEngine (zero network/framework imports)              |
|  - LocalImageStore (ImageStorageInterface -> backend/storage/leaf_images/)    |
+----------------+--------------------------------------------+-----------------+
                 |                                            |
                 v                                            v
+----------------------------------+        +-----------------------------------+
|    Cloud Firestore (Spark)       |        |      OpenWeatherMap REST API      |
|  firebase/firestore.rules        |        |  weather + 5-day/3h forecast      |
|                                  |        +-----------------------------------+
|  users, farms, devices,          |
|  readings, assessments, alerts,  |
|  leaf_images, disease_rules,     |
|  weather_cache                   |
+----------------------------------+
```

*(Firebase Spark free tier is used throughout: Google Sign-In + Firestore only, with leaf photos stored behind `ImageStorageInterface` on the backend instead of Firebase Storage.)*

---

## 2. Repository Structure

```text
.
├── app/                   # Flutter farmer app (Android-first + Chrome Web)
├── backend/               # FastAPI backend, pure-Python Risk Fusion Engine, CSV scripts
│   ├── app/
│   │   ├── auth/          # Firebase ID token & ESP32 X-Device-Key verification
│   │   ├── db/            # DatabaseRepository & FirestoreRepository
│   │   ├── engine/        # Pure-Python risk_engine.py, crop_stage.py, rule_loader, CSV tools
│   │   ├── routers/       # farms, sensors, risk, leaf, rules, users, admin
│   │   ├── seed/          # rules_template.json (8/9 diseases temp/humidity filled, verified: false)
│   │   ├── services/      # weather_service.py, soil_service.py, assessment_service.py, alert_service.py, fcm_service.py, leaf_inference.py
│   │   └── storage/       # ImageStorageInterface & LocalImageStore
│   ├── scripts/           # import_rules_csv.py, import_actions_csv.py, seed_rules_firestore.py, provision_device.py, set_admin_claim.py
│   └── tests/             # pytest unit, API, CSV, risk engine, & leaf inference tests
├── firmware/              # Phase 5 ESP32 moisture-only sketch + calibration guide
├── firebase/              # firestore.rules, firestore.indexes.json, emulator security tests
├── docs/                  # API_CONTRACT.md, DATABASE_SCHEMA.md, CSV research templates
├── admin/                 # Flutter admin web dashboard (Overview, Devices, Analytics, Rules Editor)
└── ml/                    # Phase 6 dataset prep (ml_prepared.zip), train_colab.ipynb, & model/ export target
```

---

## 3. Data Flow

1. **Soil Readings (`sensors.py`, `soil_service.py`):**
   - **Moisture (`0–100%`):** Comes from a paired ESP32 (`POST /api/v1/sensors/ingest` with `soilMoisturePct` + NTP-synced UTC `recordedAt`), manual entry (`/readings/manual`), or simulated moisture mode (`/readings/simulated`). Moisture readings expire after **24 hours** (`SOIL_MAX_STALE_HOURS=24`).
   - **Soil pH (`0–14`):** Entered manually by the farmer (from their Soil Health Card) via `/readings/manual` and expires after **30 days** (`SOIL_PH_MAX_STALE_DAYS=30`). `/sensors/ingest` rejects any `soilPh` field (`422`).
   - **Independent Merging:** `resolve_latest_soil_state()` inspects recent farm readings and resolves moisture and pH independently, keeping each metric's own `source` (`esp32` / `manual` / `simulated`) and `recordedAt` timestamp. Expired values become `None` (`missing` in the risk engine, never treated as safe).

2. **Weather Data (`weather_service.py`):**
   - On `POST /api/v1/farms/{farmId}/assess`, `WeatherService` rounds the farm's `(latitude, longitude)` to 2 decimal places (`gridKey`, e.g., `21.01_75.56`) and checks Firestore `weather_cache/{gridKey}`.
   - Fresh cache (`< 30 min`) is reused without calling external APIs. If expired or absent, live weather + 48h forecast is fetched from OpenWeatherMap (`air_temp_c`, `air_humidity_pct`, `forecast_max_humidity_pct`, `forecast_rain_mm`), and true past-24h observed rainfall (`rain_24h_mm` / `rain24hMm`, sum of the trailing 24 hours in mm) is fetched from Open-Meteo (`hourly=rain&past_days=1&forecast_days=1&timezone=UTC`, no API key; returns `None` / `missing` if unavailable or incomplete).
   - If the OpenWeatherMap API fails: cached weather `<= 24 hours` old is returned with `cached: true` / `stale: true`; cached weather `> 24 hours` old raises `WeatherCacheExpiredError` and marks temperature, humidity, and rainfall as `missing`.
   - Air temperature, humidity, and rainfall never come from hardware sensors.

3. **Disease Rules (`disease_rules` collection):**
   - Stored in Firestore (`disease_rules/{ruleId}`), seeded from `backend/app/seed/rules_template.json` / `docs/RULES_TO_RESEARCH.csv` + `docs/PREVENTIVE_ACTIONS_TO_RESEARCH.csv`.
   - Currently `8/9` diseases have cited `air_temp_c` (weight `35`) and `air_humidity_pct` (weight `65`) configured (`16/135` parameter rows; `turmeric__rhizome_rot` has `0` configured), plus `29` cited preventive actions across all `9` diseases. All carry `"verified": false` pending final manual sign-off.
   - Partial rules (`min`/`max` without positive `weight`) and invalid unit ranges (`% > 100`, negative rainfall, `pH` outside `0–14`) are blocked by CSV validation, seed validation, and `PUT /api/v1/admin/rules/{ruleId}`.

4. **Risk Fusion Engine (`backend/app/engine/risk_engine.py`):**
   - Pure Python module with zero framework/network imports.
   - Merges weather, merged soil moisture/pH, farm Soil Health Card N-P-K, calculated `crop_stage` (from `sowingDate`), farmer insect reports + seasonal defaults, and optional `leaf_disease_match`.
   - Excludes unconfigured rules (`not_configured`) and missing/expired inputs (`missing`).
   - Requires available weight `>= 50%` of total configured weight (`insufficient_data` otherwise).
   - Computes `score = (matched_weight / available_weight) * 100`, classifies using the **unrounded** score (`< 40.0` Low, `40.0–<70.0` Medium, `>= 70.0` High), and returns structured codes (`matched`, `unmatched`, `missing`, `not_configured`, `preventive_actions_localized`).

5. **Farmer App (`app/`):**
   - Renders weather + source/updated time (with cached/expired banners), **Soil Readings** with separate Moisture and pH lines (each with `Sensor / Manual / Simulated` + `Last updated`), and disease cards.
   - Builds localized "Why this risk?" explanations and disease/parameter names in **English, Marathi, and Hindi** from `.arb` strings, plus Text-to-Speech (Read Aloud) and local offline caching of the last assessment.

---

## 4. Setup Steps

### Prerequisites
- Python **3.12** (`backend/.venv`)
- Flutter SDK (tested with `l10n.yaml` codegen)
- Firebase project on Spark free plan (Google Sign-In enabled + Firestore created)
- OpenWeatherMap free API key
- Optional for hardware: ESP32 DevKit, capacitive soil moisture sensor, Arduino IDE

### A. Backend Setup (`backend/`)

1. Create and activate the Python 3.12 virtual environment and install dependencies:
   ```bash
   cd backend
   python3.12 -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   ```
2. Copy `.env.example` to `backend/.env` (never commit `.env`):
   ```bash
   cp ../.env.example .env
   ```
3. Download your Firebase Admin SDK service account JSON from **Firebase Console -> Project Settings -> Service accounts -> Generate new private key**, and save it to:
   ```text
   backend/secrets/firebase-adminsdk.json
   ```
   *(Ignored by `.gitignore`; update `FIREBASE_CREDENTIALS_PATH` and `FIREBASE_PROJECT_ID` in `backend/.env`.)*
4. Start the backend server (bind `0.0.0.0` so Chrome, emulators, phones, and ESP32 on LAN can reach it):
   ```bash
   cd backend
   .venv/bin/uvicorn app.main:app --host 0.0.0.0 --port 8000
   ```
   Verify `GET http://127.0.0.1:8000/api/v1/health` reports `"firebaseConfigured": true` and `"openweatherConfigured": true`.

### B. Firestore Rules, Indexes & Rule Seeding

1. Deploy Firestore security rules and indexes from `firebase/`:
   ```bash
   cd firebase
   firebase deploy --only firestore:rules,firestore:indexes
   ```
2. Seed the 9 disease rule documents into Firestore (`disease_rules` collection):
   ```bash
   cd backend
   .venv/bin/python scripts/seed_rules_firestore.py
   ```
   *(If an older combined `groundnut__early_and_late_leaf_spot` document exists from earlier setup, delete it in the Firestore Console or script.)*

### C. Flutter Farmer App (`app/`)

1. Generate localization files and install packages:
   ```bash
   cd app
   flutter pub get
   flutter gen-l10n
   ```
2. Ensure FlutterFire is configured (`app/lib/firebase_options.dart`) for your Firebase Web/Android apps and Google Sign-In SHA-1 fingerprint is registered in Firebase Console for Android.
3. Run the app:
   - **Chrome (Web):** defaults automatically to `http://127.0.0.1:8000/api/v1`
     ```bash
     cd app
     flutter run -d chrome
     ```
   - **Android Emulator:** defaults automatically to `http://10.0.2.2:8000/api/v1`
     ```bash
     cd app
     flutter run -d android
     ```
   - **Physical Android Phone (same Wi-Fi):** pass your laptop's LAN IP via `--dart-define` or update the server URL inside Settings/Login:
     ```bash
     cd app
     flutter run -d android --dart-define=BACKEND_BASE_URL=http://<LAPTOP_LAN_IP>:8000/api/v1
     ```

### D. ESP32 Soil Moisture Node (`firmware/`)

1. Provision a device key from `backend/`:
   ```bash
   cd backend
   .venv/bin/python scripts/provision_device.py --device-id esp32-mh-001
   ```
2. Pair `esp32-mh-001` and the printed `deviceKey` in the Flutter app under **Sensor & Soil Entry -> Pair ESP32 Sensor**.
3. Copy `firmware/cropguard_esp32/secrets.h.example` to `firmware/cropguard_esp32/secrets.h` and fill in your 2.4 GHz Wi-Fi credentials, laptop LAN IP URL, `DEVICE_ID`, and `DEVICE_API_KEY`.
4. Follow [firmware/README.md](firmware/README.md) for the 3-wire wiring diagram (`GPIO 34`), uploading `cropguard_esp32.ino`, and calibrating `MOISTURE_RAW_DRY` and `MOISTURE_RAW_WET`.

### E. Admin Web Dashboard (`admin/`)

1. Grant your Firebase UID the `admin` custom claim:
   ```bash
   cd backend
   .venv/bin/python scripts/set_admin_claim.py --uid <YOUR_FIREBASE_UID>
   ```
2. Run the admin web app in Chrome:
   ```bash
   cd admin
   flutter run -d chrome
   ```

### F. Leaf Disease CNN Training & Deployment (`ml/`)

See [ml/README.md](ml/README.md) for dataset attribution, `ml/data/ml_prepared.zip` (`10` active classes + `2,703` OOD images), local Apple MPS training ([ml/train_local.py](ml/train_local.py)) and Colab T4 steps ([ml/train_colab.ipynb](ml/train_colab.ipynb)), and the experimental ONNX artifacts placed in `ml/model/` (`model.onnx`, `model.onnx.data`, `labels.json`, `calibration.json`). Note `onion__purple_blotch`, `onion__stemphylium_blight`, and `turmeric__rhizome_rot` are unsupported, and Onion leaf photos return `unsure` (`healthyOnlyCrops: ["onion"]`).

---

## 5. Environment Variables & Build Flags

### Backend (`backend/.env` — loaded by `backend/app/config.py`)

| Variable | Default | Purpose |
| :--- | :--- | :--- |
| `APP_ENV` | `development` | Environment name (`development`, `production`, etc.) |
| `HOST` | `0.0.0.0` | Uvicorn bind host |
| `PORT` | `8000` | Uvicorn bind port |
| `FIREBASE_CREDENTIALS_PATH` | `./secrets/firebase-adminsdk.json` | Path to Firebase Admin service account JSON |
| `FIREBASE_PROJECT_ID` | `""` | Firebase project ID |
| `OPENWEATHER_API_KEY` | `""` | OpenWeatherMap API key (returns `503` if unset & uncached) |
| `WEATHER_CACHE_TTL_MINUTES` | `30` | Cache duration before refreshing OpenWeatherMap |
| `WEATHER_MAX_STALE_HOURS` | `24` | Max age for cached weather before marking weather missing |
| `SOIL_MAX_STALE_HOURS` | `24` | Max age for soil moisture before marking moisture missing |
| `SOIL_PH_MAX_STALE_DAYS` | `30` | Max age for manual soil pH before marking pH missing |
| `IMAGE_STORAGE_BACKEND` | `local` | Leaf image storage backend (`ImageStorageInterface`) |
| `LOCAL_IMAGE_STORAGE_DIR` | `./storage/leaf_images` | Local directory for uploaded leaf photos |
| `LEAF_MODEL_DIR` | `../ml/model` | Directory containing `model.onnx`, `labels.json`, and `calibration.json` (`"Coming soon"` when missing) |
| `MAX_LEAF_IMAGE_BYTES` | `5242880` | Max uploaded photo size (`5 MB`) |
| `RISK_MEDIUM_MIN` | `40.0` | Lower bound for `medium` risk (`>= 40.0` and `< 70.0`) |
| `RISK_HIGH_MIN` | `70.0` | Lower bound for `high` risk (`>= 70.0`) |
| `MIN_AVAILABLE_WEIGHT_RATIO` | `0.5` | Minimum fraction (`50%`) of configured weight required |
| `ALERT_COOLDOWN_HOURS` | `24` | Per `(farmId, diseaseId)` alert deduplication window |
| `SCHEDULER_INTERVAL_MINUTES` | `60` | Config placeholder for scheduled risk checks |

*Test-only flag:* `CROPGUARD_IGNORE_DOTENV=1` is set in `backend/tests/conftest.py` so `pytest` never reads your local `.env`.

### Flutter (`app/lib/core/config/app_config.dart`)

| Flag | Default | Purpose |
| :--- | :--- | :--- |
| `BACKEND_BASE_URL` | `http://127.0.0.1:8000/api/v1` (Web) / `http://10.0.2.2:8000/api/v1` (Android) | Override API URL at build time via `--dart-define=BACKEND_BASE_URL=...` (also editable in-app) |

---

## 6. How Rules and `verified` Flags Work

1. **No Invented Agronomic Claims:** Every rule parameter and preventive action begins as placeholder demo data with `"verified": false` and `"source": ""`.
2. **Banner Protection:** Whenever any evaluated disease rule has `verified: false`, the app displays the localized banner **"Demo data, not farming advice"** (`डेमो डेटा, शेती सल्ला नाही` / `डेमो डेटा, कृषि सलाह नहीं`).
3. **Alert Gating:** High-risk alert records are only created when **`level == "high"` AND `verifiedRule == true`**, and no alert was recorded for that `(farmId, diseaseId)` in the last **24 hours**. Unverified rules never trigger high-risk alerts.
4. **CSV Research Workflow (for populating cited university/ICAR/MPKV data):**
   - Fill parameter ranges, weights, `source`, and `verified` in `docs/RULES_TO_RESEARCH.csv`, validate & export to `rules_template.json`:
     ```bash
     cd backend
     .venv/bin/python scripts/import_rules_csv.py
     ```
   - Fill English/Marathi/Hindi preventive advice, `source`, and `verified` in `docs/PREVENTIVE_ACTIONS_TO_RESEARCH.csv`, validate & merge into `rules_template.json` (without overwriting parameters):
     ```bash
     cd backend
     .venv/bin/python scripts/import_actions_csv.py
     ```
   - Re-seed Firestore with `scripts/seed_rules_firestore.py`.

---

## 7. Test Cases & Verification Status

### Automated Tests Observed in Current Codebase

| Suite | Command | Last Verified Result | What Is Covered |
| :--- | :--- | :--- | :--- |
| **Backend + ML (`pytest`)** | `backend/.venv/bin/pytest -q ml/tests backend/tests` | **80 passed** (`73` backend + `7` ML; offline in-memory repo, mocked OpenWeatherMap/Open-Meteo/FCM, real ONNX & stubbed CNN tests) | Risk engine boundaries (`39.5`..`70.0`), 8 configured diseases (`35/65` weights) + unconfigured rhizome rot, partial-rule rejection (`csv_rules.py` & `PUT /admin/rules/{ruleId}`), farmer isolation & admin claim checks, OpenWeatherMap + Open-Meteo trailing-24h rain sum & 24h weather/moisture / 30d pH expiry, scheduled checks + 24h FCM cooldown, real ONNX (`groundnut_rust_test.jpg`, `14` CC non-leaf photos `0/14` false-accepts, `onion` -> `unsure`) + stubbed CNN inference tests, & dataset MD5/dHash/packaging (`ml/tests`) |
| **Farmer App (`app/`)** | `cd app && flutter gen-l10n && flutter analyze && flutter test` | **0 analyze issues, 16 tests passed** (mocked HTTP, auth, TTS) | Dashboard weather (`Rain: unavailable` when `rain24hMm` is `null`) + Moisture/pH source lines, leaf attachment, localized Why-Risk & Hindi/Marathi TTS fallback (`en`, `mr`, `hi`), `History` chart, `About & Privacy`, `SensorPairingScreen` `"No sensor connected"`, `LeafPhotoScreen` `Experimental`/`Unsure`/rejections/not-supported notices |
| **Admin Dashboard (`admin/`)** | `cd admin && flutter analyze && flutter test` | **0 analyze issues, 2 tests passed** (mocked HTTP & auth) | Rejects non-admin users; Admin views Overview, Devices, Analytics, and saves edited Disease Rules |
| **Firestore Security Rules** | `cd firebase/tests && npm test` *(requires Firestore Emulator)* | **4 passed** (`security_rules.test.js` on Firestore Emulator) | FarmerA own-data access, farmerB blocked, blocking self-assigned admin role or `disease_rules` writes, admin read & `disease_rules` write |

### Key Backend & Flutter Test Functions
- **Risk Engine (`backend/tests/test_risk_engine.py`):** `test_engine_has_no_framework_or_network_imports`, `test_score_boundaries_and_unrounded_classification`, `test_configurable_thresholds`, `test_missing_data_excluded_and_under_half_returns_insufficient_data`, `test_empty_and_unconfigured_rules_do_not_count_as_matched_or_unmatched`, `test_all_nine_diseases_reach_low_medium_high_with_placeholder_rules`, `test_partially_configured_rule_separates_not_configured_parameters`, `test_all_four_crops_with_categorical_pests_and_explanations`, `test_crop_stage_computation`, `test_missing_weather_parameters_excluded_and_soil_temperature_ignored`, `test_soil_ph_does_not_repeat_unit_in_reason`.
- **API & Storage (`backend/tests/test_api.py`, `test_phase1_baseline.py`, CSV suites):** `test_missing_keys_return_explicit_errors_never_fake_data`, `test_farmer_isolation_and_admin_role_checks`, `test_assess_weather_caching_and_verified_24h_alert_dedup`, `test_leaf_upload_owner_only_and_device_provisioning`, `test_weather_failure_without_cache_marks_weather_params_missing`, `test_temperature_reads_from_weather_and_stale_cache_is_labeled`, `test_cached_weather_older_than_24_hours_marks_weather_missing`, `test_soil_reading_older_than_24_hours_marks_soil_missing`, `test_merged_moisture_and_manual_ph_and_missing_ph_excluded`, `test_sensor_ingest_rejects_out_of_range_and_unsynced_ntp`, plus 6 CSV validation/import tests.

### Manual Test Checklist *(Needs Live Server, Browser/Phone & Physical ESP32)*
- [ ] **Health Check:** Confirm `GET http://127.0.0.1:8000/api/v1/health` returns `firebaseConfigured: true` and `openweatherConfigured: true`.
- [ ] **Auth & Farm Setup:** Sign in with Google on Chrome/Android, create a farm with district & sowing date, confirm farm appears on Dashboard.
- [ ] **Soil pH & Simulated Moisture:** Open **Sensor & Soil Entry**, save manual pH `6.5` alone, enable Simulated Mode, send simulated moisture, and verify Dashboard shows Moisture (`Source: Simulated`) and pH (`Source: Manual`) on separate lines.
- [ ] **Risk Assessment & Leaf Photo:** Upload a JPEG/PNG leaf photo (verify **"Experimental"** or **"Unsure"** screening result and `"not diagnostic"` disclaimer; **"Coming soon"** only when `ml/model/` is empty), tap **Check Disease Risk**, confirm `"Demo data, not farming advice"` banner appears, and open **Why this risk?**.
- [ ] **Languages & Read Aloud:** Switch between **English**, **Marathi**, and **Hindi** in Settings; test **Read Aloud** (verify either spoken output or the localized voice-unavailable card with English / approximate Hindi fallback in Marathi).
- [ ] **History & About:** Confirm the past assessment appears in **History** with trend chart, and inspect **About & Privacy**.
- [ ] **ESP32 Hardware & `curl`:** Test `POST /api/v1/sensors/ingest` using `curl` (see [firmware/README.md](firmware/README.md)), then flash `cropguard_esp32.ino`, calibrate dry/wet raw ADC, and observe live uploads updating Dashboard Moisture to `Source: Sensor`.

---

## 8. Known Limitations

1. **Unverified rules & preventive actions:** Although `8/9` diseases have cited `air_temp_c` and `air_humidity_pct` values (`35` / `65` design weights) and `29` cited preventive actions exist, all still have `verified: false` pending manual review; `turmeric__rhizome_rot` has `0` configured parameters and the other `13` parameters per disease (rainfall, soil, stage, pests, NPK, leaf photo) are not yet configured (so weather currently drives risk scores until remaining parameters are verified).
2. **Weather grid approximation & missing rain fallback:** Farm coordinates are rounded to `0.01°` (~1.1 km grid) and fetched from OpenWeatherMap point forecasts (`humidity`, `temp`) plus Open-Meteo trailing-24h hourly rainfall (`rain24hMm`). If Open-Meteo fails or returns incomplete hours, `rain24hMm` is `null` (`missing`), never defaulted to `0`.
3. **Device-dependent TTS voices:** Marathi (`mr-IN`) and Hindi (`hi-IN`) Read-Aloud depend on voices installed in the browser or Android TTS engine; when missing, speaking is blocked cleanly and an explicit fallback button is shown (including optional approximate Hindi playback for Marathi).
4. **Experimental Leaf AI only & unverified on real field photos:** MobileNetV3-Large was trained locally (`ml/train_local.py`) and wired experimentally into `ml/model/` (`model.onnx`, `model.onnx.data`, `labels.json`, `calibration.json`). Because **`onion__purple_blotch`**, **`onion__stemphylium_blight`**, and **`turmeric__rhizome_rot`** are marked **"not supported"**, `onion` is listed in `healthyOnlyCrops` so all Onion photos conservatively return **Unsure**. Although public Mendeley held-out accuracy is `99.72%` (`1,406` images) and CC-licensed non-leaf false-accept rate is `0/14` under the `cal >= 0.70` + `raw >= 0.45` + `max_logit >= 2.00` guard, real Maharashtra smartphone field photos remain unverified.
5. **ESP32 moisture calibration & hardware untested:** The firmware supports resistive LM393 probes (`AO` on `GPIO 34`, `3.3V`, `MOISTURE_RAW_DRY`, `MOISTURE_RAW_WET`) and compiles via `arduino-cli`, **but `cropguard_esp32.ino` has not been flashed or tested on a physical ESP32 board yet** (`esp32-mh-003` is provisioned in Firestore, unpaired and with zero hardware readings). Also note that HTTPS uploads use `WiFiClientSecure.setInsecure()` for student demo convenience (skipping TLS root CA pinning, which should be replaced with CA pinning for production).
6. **Live Android FCM, farmer evaluation & cloud hosting pending:** APScheduler and FCM push code exist and pass mocked unit tests (plus offline `backend/scripts/simulate_alert.py` proof), but no physical Android FCM token or live high-risk push has been tested yet; API latency is benchmarked only locally against emulators (`docs/PHASE8_BOM_COSTS_AND_EVALUATION.md`), farmer evaluation is **not measured**, and services currently run locally pending [DEPLOY.md](DEPLOY.md).

---

## 9. Viva Q&A (Architecture, Risk Computation & Design Decisions)

### Q1. How is a CropGuard risk score computed step by step?

Using the current `cotton__bacterial_blight` rule in `backend/app/seed/rules_template.json` (total configured weight = `100.0`: `air_temp_c` `30–40 °C` weight `35.0`, `air_humidity_pct` `85–100%` weight `65.0`; remaining `13` parameters are currently `not_configured`):

1. **Collect Normalized Farm Inputs (`POST /assess`):**
   Suppose OpenWeatherMap reports `air_temp_c = 28.0 °C` and `air_humidity_pct = 90.0%` while rainfall/soil/pest rules remain `not_configured`:
   - **Matched parameters (inside favourable range):**
     - `air_humidity_pct = 90.0%` (`85.0–100.0`, weight `65.0`) -> **`matched_weight = 65.0`**
   - **Unmatched parameters (available, outside favourable range):**
     - `air_temp_c = 28.0 °C` (`30.0–40.0`, weight `35.0`) -> **`unmatched_weight = 35.0`**
   - **Not configured / missing parameters:** Excluded completely from both numerator and denominator.

2. **Check Minimum Data Completeness (`>= 50%`):**
   - `available_weight = matched_weight + unmatched_weight = 65.0 + 35.0 = 100.0` (`100% >= 50%`, so scoring proceeds). If OpenWeatherMap fails and no `<24h` cache exists, both `air_temp_c` and `air_humidity_pct` become `missing` (`available_weight = 0.0 < 50%`), returning `level = "insufficient_data"` (`"Not enough data"`) and `score = None`.

3. **Compute Weighted Risk Score:**
   $$\text{score} = \frac{\text{matched\_weight}}{\text{available\_weight}} \times 100 = \frac{65.0}{100.0} \times 100 = 65.0$$

4. **Classify Using the Unrounded Score:**
   - Thresholds (`EngineThresholds`): `< 40.0` = `low`, `40.0 <= score < 70.0` = `medium`, `>= 70.0` = `high`.
   - Since `40.0 <= 65.0 < 70.0`, the result is **`medium`** (whereas if `air_temp_c` were `32.0 °C`, score = `100.0` -> **`high`**).
   - *Why compare unrounded?* If a weighted score is `69.5`, UI rounding might display `70`, whereas `69.5 < 70.0` ensures consistent classification as **`medium`** without threshold drift.

---

### Q2. Why does CropGuard send High-risk alerts ONLY from verified rules (`verifiedRule == true`)?
Because sending push notifications for unverified demo thresholds could cause farmers to spend money on unnecessary sprays or false alarms. Separating `"Demo data, not farming advice"` rules from `verifiedRule == true` pushes (enforced with a 24-hour per-`(farmId, diseaseId)` cooldown in `alert_service.py`) ensures safety first: unverified rules remain educational and inspectable without alerting farmers prematurely.

### Q3. Why does CropGuard exclude missing or expired inputs instead of treating them as zero?
Treating a missing reading (for example, offline weather, failed Open-Meteo `rain24hMm`, or an expired `>24h` moisture sensor / `>30d` pH entry) as `0` would silently pull the risk score down and give the farmer a false sense of safety. Instead, excluding missing weights from the `available_weight` denominator reflects true uncertainty and returns `insufficient_data` whenever less than half (`< 50%`) of the rule weight is present.

### Q4. Why is ESP32 moisture separated from manual soil pH, and why use `GPIO 34`?
A capacitive soil moisture probe works reliably at `3.3V` on ESP32 ADC1 (`GPIO 34`) without extra voltage-divider/buffer hardware, while soil pH changes slowly and farmers already obtain reliable pH values from lab Soil Health Cards. Keeping ESP32 moisture on a **24-hour** freshness limit and manual pH on a **30-day** freshness limit reduces hardware cost and prevents unnecessary failures in the field. On ESP32 boards, `ADC2` pins share hardware resources with the Wi-Fi driver and fail while Wi-Fi is active; `GPIO 34` (`ADC1_CH6`) reads reliably alongside HTTP uploads.

---

## 10. Honest Future Work & Related Documents
- **Remaining Agronomic Rules:** Verify the `8/9` configured diseases in Admin Dashboard, supply soil/rainfall/crop-stage/pest parameters where cited, and research Maharashtra parameters for **Turmeric rhizome rot** (`turmeric__rhizome_rot`).
- **Pest Prediction Module (Stage 1 Proposed — Awaiting Approval):** Implement `pest_rules` + Stage 2 pest-pressure scoring reusing `RiskFusionEngine` (see [docs/PEST_PREDICTION_STAGE1.md](docs/PEST_PREDICTION_STAGE1.md)).
- **Leaf AI Expansion:** Collect properly verified, field-captured Maharashtra images for Onion (*purple blotch* & confirmed *Stemphylium blight*), Cotton, and Turmeric.
- **Cloud Deployment & Web Push:** Deploy FastAPI + swap `LocalImageStore` to cloud object storage ([DEPLOY.md](DEPLOY.md)), test physical Android FCM push + ESP32 hardware calibration ([HARDWARE_SETUP.md](HARDWARE_SETUP.md)), configure **VAPID keys** for browser/web push alerts, and complete farmer field evaluation ([docs/PHASE8_BOM_COSTS_AND_EVALUATION.md](docs/PHASE8_BOM_COSTS_AND_EVALUATION.md)).

---

## 11. Hardware Test Results *(Untested — Fill During Physical Board Bench Test)*

> **Status:** Physical ESP32 hardware testing has **not been executed yet**. Fill in the blanks below after flashing and calibrating `firmware/cropguard_esp32/cropguard_esp32.ino`.

| Measurement / Check | Status | Recorded Value *(Fill In Live)* | Notes |
| :--- | :---: | :--- | :--- |
| Provisioned Device ID | Provisioned *(Unpaired)* | `esp32-mh-003` | Provisioned in Firestore; pair in app before upload |
| Dry-Air Raw ADC (`MOISTURE_RAW_DRY`) | **Untested** | `____________` *(default `3800`)* | Steady 10-sample average in dry open air (`CALIBRATION_MODE = true`) |
| Tap-Water Raw ADC (`MOISTURE_RAW_WET`) | **Untested** | `____________` *(default `1500`)* | Lower probe forks only in clean tap water (`CALIBRATION_MODE = true`) |
| First `HTTP 201` Upload Time (`s`) | **Untested** | `____________` seconds | First POST to Render may take `30–50+ s` if instance slept |
| Farmer App Dashboard (`Source: Sensor`) | **Untested** | `____________` *(Yes / No)* | Confirm moisture %, IST timestamp & `Source: Sensor` on `cropguard-6f5d3.web.app` |
