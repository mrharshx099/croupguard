# CropGuard — Phase 8: Hardware BOM, Cloud Cost Estimates, Local Benchmark & Evaluation Form

> [!IMPORTANT]
> **Estimates & Unmeasured Items Notice (`2026-12-09`)**
> - All hardware prices and cloud operating figures in Sections 1 and 2 are **planning estimates as of `2026-12-09`** (retail Indian electronics component estimates and published free/starter cloud plan assumptions), NOT vendor quotes.
> - Section 3 reports **local TCP loopback latency measurements only** (`uvicorn` + Firebase Auth/Firestore Emulators with warmed `weather_cache`). Production cloud latency and live upstream weather latency are **not measured**.
> - Section 4 contains the farmer user-evaluation form template and a **blank results table (`Not measured`)**. No farmer field study has been run yet.

---

## 1. Hardware Bill of Materials (BOM) — Estimates (`2026-12-09`)

Matches the current single-sensor firmware architecture (`firmware/cropguard_esp32/cropguard_esp32.ino` — capacitive soil moisture on `ADC1 GPIO 34`, Wi-Fi HTTP POST + NTP sync; soil pH entered manually from Soil Health Cards, temperature/humidity/rain from weather APIs).

| # | Component | Specification Used in CropGuard | Qty | Estimated Unit Cost (INR) | Notes / Assumptions (`2026-12-09` Estimate) |
| :--- | :--- | :--- | :---: | :---: | :--- |
| 1 | **ESP32 DevKit v1** (30/38-pin) | ESP-WROOM-32, Wi-Fi `802.11 b/g/n`, `3.3V` logic, `GPIO 34` (`ADC1`) | 1 | `₹350 – ₹550` *(Estimate)* | Generic retail online India module pricing |
| 2 | **Capacitive Soil Moisture Sensor** | `v1.2` / `v2.0`, `3.3V–5V` VCC, corrosion-resistant capacitive probe | 1 | `₹90 – ₹180` *(Estimate)* | Avoids resistive probe corrosion; requires per-unit dry/wet calibration |
| 3 | **Dupont Jumper Wires (F-F, 20 cm)** | 3 wires (`3V3` -> `VCC`, `GND` -> `GND`, `GPIO 34` -> `AOUT`) | 3 (1 pack) | `₹30 – ₹60` *(Estimate)* | Bundled pack of 10–40 cables |
| 4 | **Micro-USB Cable + 5V Supply / Power Bank** | USB Type-A to Micro-USB (or USB-C depending on board) + `5V / 1A` USB power source | 1 set | `₹150 – ₹450` *(Estimate)* | Bench USB laptop power = `₹0` extra; field power bank / solar add-on varies |
| 5 | *(Optional)* **IP65 Weatherproof Enclosure + Cable Gland** | Field protection around ESP32 + connector | 1 | `₹120 – ₹300` *(Estimate)* | Recommended for outdoor irrigation plots |
| | **Estimated Total per Node (Bench Prototype)** | Items 1–3 (+ USB cable) | **1 node** | **~`₹470 – ₹790` *(Estimate)* | Excludes smartphone, Wi-Fi hotspot/router, & field waterproof casing |
| | **Estimated Total per Node (Field Box)** | Items 1–5 | **1 node** | **~`₹740 – ₹1,540` *(Estimate)* | Estimate assumes existing farm Wi-Fi/hotspot range |

---

## 2. Cloud & API Cost Estimate — Estimates (`2026-12-09`)

Assumptions for **B.Tech Student Demo & Small Maharashtra Pilot** (`<= 50` active farms, hourly scheduled assessment + manual checks, cached weather per `0.01°` ~1.1 km grid cell for `30 min`, `<= 5 MB` leaf photos):

| Service / Layer | Current Stack | Plan Assumed | Published Free-Tier Capacity / Constraint *(Verify at deploy time)* | Estimated Monthly Cost (`2026-12-09`) |
| :--- | :--- | :--- | :--- | :--- |
| **Firebase Auth, Cloud Firestore & FCM** | Google Firebase (`cropguard-6f5d3`) | **Spark Plan (Free)** | Google Sign-In + Firestore `50k` reads / `20k` writes / `1 GiB` storage per day + unlimited FCM sends | **`₹0 / $0` *(Estimate)* | Stay within Spark quotas by `0.01°` weather caching and `limit` queries |
| **FastAPI Backend Hosting** | Docker / Python 3.12 (`uvicorn` + ONNX CPU + APScheduler) | **Render Web Service (Free / Hobby Starter)** or **Cloud Run** | Render Free spins down after `15 min` idle (pauses APScheduler) and needs ~512 MB+ RAM for `model.onnx` (~17 MB) + `onnxruntime`; Starter `~$7/mo` or Cloud Run pay-per-request free tier | **`$0` *(Student Demo)* to `~$7/mo` (`₹600`) *(Always-on Estimate)*** | `LocalImageStore` must be swapped behind `ImageStorageInterface` on ephemeral cloud disks |
| **Admin Dashboard Web Hosting** | Flutter Web (`admin/build/web`) | **Firebase Hosting (Spark)** or **Render Static** | Static HTML/JS bundle (`10 GB` storage / `360 MB/day` on Spark) | **`₹0 / $0` *(Estimate)* | Zero backend compute cost |
| **Weather Data (Current + Forecast)** | **OpenWeatherMap API** (`2.5/weather` & `forecast`) | **OpenWeatherMap Free Plan** | `60` calls/min, `1,000,000` calls/month; `30-min` `0.01°` grid cache limits repeated calls per village/district | **`₹0 / $0` *(Estimate)* | Requires `OPENWEATHER_API_KEY` env var |
| **Trailing 24h Rain (`rain24hMm`)** | **Open-Meteo API** (`/v1/forecast?hourly=rain`) | **Non-commercial Free API** | No API key required; rate-limited (~`10,000` calls/day fair use); paid commercial licence required for commercial SaaS | **`₹0 / $0` *(Estimate, Non-commercial/Academic)*** | Falls back cleanly to `None` (`missing`) on failure |
| **Leaf Image Persistence (Production)** | Currently **`LocalImageStore`** -> Swap to **Cloudflare R2** / **GCS** | Object Storage Free Tier | R2 `10 GB` free/month (requires billing card on file); GCS Blaze `5 GB` (`$0.02/GB-mo` after free tier) | **`$0` *(within free tier)* to `< $1/mo` *(Estimate)*** | Required so uploaded leaf photos survive container restarts |

---

## 3. API Latency Benchmark (`backend/scripts/benchmark_api.py`) — Local Run

- **Execution Environment (Observed `2026-12-09`):**
  - Loopback HTTP (`http://127.0.0.1:8011/api/v1`) on local Apple Mac (`uvicorn app.main:app`, `APP_ENV=test`), connected to local **Firebase Authentication Emulator (`127.0.0.1:9099`)** and **Cloud Firestore Emulator (`127.0.0.1:8080`)**.
  - Weather snapshot for Pune (`18.52, 73.86`) pre-warmed in `weather_cache` inside the Firestore Emulator so measurements reflect FastAPI routing + Firebase Auth verification + Firestore reads/writes + pure Python `RiskFusionEngine` execution across all rules (`onion` + rule loading).
  - **Requests:** `N = 20` timed requests per endpoint after `3` warmup requests (`2026-12-09T17:36:43Z`).
  - **Not Measured:** Live Cloud Firestore over WAN, live external OpenWeatherMap/Open-Meteo HTTP calls, and remote Render/Cloud Run cold starts are **not measured**.

| Endpoint | Warmup | Measured `N` | Min (ms) | Mean (ms) | `p50` Median (ms) | `p95` (ms) | Max (ms) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `GET /api/v1/health` | 3 | 20 | `0.50` | `0.55` | **`0.54`** | **`0.64`** | `0.82` |
| `POST /api/v1/farms/{farmId}/readings/manual` | 3 | 20 | `3.88` | `4.33` | **`4.35`** | **`4.75`** | `4.90` |
| `POST /api/v1/farms/{farmId}/assess` | 3 | 20 | `14.13` | `17.15` | **`16.29`** | **`19.90`** | `29.09` |

Re-run command:

```bash
cd firebase && ./tests/node_modules/.bin/firebase emulators:exec --only firestore,auth --project demo-cropguard '
  cd ../backend
  FIRESTORE_EMULATOR_HOST=127.0.0.1:8080 FIREBASE_AUTH_EMULATOR_HOST=127.0.0.1:9099 FIREBASE_PROJECT_ID=demo-cropguard APP_ENV=test .venv/bin/python scripts/seed_rules_firestore.py
  # start uvicorn and run:
  .venv/bin/python scripts/benchmark_api.py --base-url http://127.0.0.1:8000/api/v1 --requests 20 --warmup 3 --emulator-setup
'
```

---

## 4. Farmer User-Evaluation Form Template (EN / MR / HI Usability & Trust Study)

*(Instructions for field interviewer: read questions aloud in English, Marathi, or Hindi according to the farmer's chosen app language. Explain clearly that rules currently display `"Demo data, not farming advice"` and leaf checks are experimental.)*

### Participant Metadata *(Do Not Record Sensitive PII)*
- **Participant Code (e.g., `F-01`):** `__________`
- **District / Taluka (Maharashtra):** `__________`
- **Primary Crop:** `[ ] Cotton   [ ] Onion   [ ] Turmeric   [ ] Groundnut`
- **App Language Tested:** `[ ] English (EN)   [ ] Marathi (MR)   [ ] Hindi (HI)`
- **Phone / Access Mode:** `[ ] Own Android Phone   [ ] Facilitator Demo Device`

### Questionnaire (10 Items)

| # | Area | Question (Facilitator Prompt) | Scale / Options |
| :---: | :--- | :--- | :--- |
| **Q1** | Usability | How easy was it to set up your farm plot (crop, district, sowing date) with minimal typing? | `1 (Very hard)` to `5 (Very easy)` |
| **Q2** | Dashboard Clarity | Could you tell immediately whether risk was Low, Medium, High, or Not Enough Data using icons/badges without relying on colour alone? | `1 (Confusing)` to `5 (Very clear)` |
| **Q3** | Soil & Weather Clarity | Did separating Weather readings (Temp/Humidity/Rain) from Soil readings (Moisture sensor vs Manual Soil Health Card pH) make sense? | `1 (Unclear)` to `5 (Very clear)` |
| **Q4** | Language Translation | In your chosen language (EN / MR / HI), were crop names, disease names, and `"Why this risk?"` reasons natural and easy to understand? | `1 (Poor)` to `5 (Very natural)` |
| **Q5** | Read-Aloud Audio | Did the **Read Aloud** feature help you understand the risk explanation? *(Note if voice was unavailable or used Hindi fallback for Marathi.)* | `[ ] Spoken clearly   [ ] Fallback used   [ ] Not helpful / Unavailable` |
| **Q6** | Preventive Actions | Were the listed preventive actions practical for your local field irrigation and spraying practices? | `1 (Not practical)` to `5 (Very practical)` |
| **Q7** | Leaf Photo Transparency | When uploading a leaf photo, did you clearly understand the `"Experimental, not a confirmed diagnosis"` / `"Unsure"` message without mistaking it for certainty? | `[ ] Yes   [ ] Partly   [ ] No` |
| **Q8** | Missing-Data Honesty | When the app showed `"Not enough data"` (instead of guessing a Low score), did you prefer that honest warning? | `[ ] Yes   [ ] No   [ ] Unsure` |
| **Q9** | Trust & Safety Disclaimer | Before verification is completed, does the `"Demo data, not farming advice"` banner build appropriate caution and trust in the tool? | `1 (Low trust)` to `5 (High trust)` |
| **Q10** | Open Feedback | What single word, translation, icon, or screen would you change to make CropGuard more useful in your village? | *(Open text response)* |

### Recorded Results Table *(Intentionally Blank — **Not Measured**)*

| Participant Code | Language (`EN/MR/HI`) | Crop | Q1 | Q2 | Q3 | Q4 | Q5 (Voice) | Q6 | Q7 (`Y/P/N`) | Q8 (`Y/N/U`) | Q9 | Key Notes (Q10) |
| :--- | :---: | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| *Not measured* | — | — | — | — | — | — | — | — | — | — | — | *Field evaluation not yet conducted.* |
