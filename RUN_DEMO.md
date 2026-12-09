# CropGuard — Local Demo Run Guide (`RUN_DEMO.md`)

Exact step-by-step commands (in order) to run the local Firestore & Auth Emulators, FastAPI backend, Farmer App, and Admin Web Dashboard on a laptop.

---

## Required Environment Variables (Names Only)

### Backend (`backend/.env`)
- `APP_ENV` (e.g. `development`)
- `HOST` (`0.0.0.0` so Chrome, emulators, phones, and ESP32 can connect)
- `PORT` (`8000`)
- `FIREBASE_CREDENTIALS_PATH` (path to service account JSON when not using emulators)
- `FIREBASE_PROJECT_ID` (e.g. `demo-cropguard` for emulator, or your Firebase project ID)
- `OPENWEATHER_API_KEY` (required for live weather; Open-Meteo `rain24hMm` needs no API key)
- `WEATHER_CACHE_TTL_MINUTES` (default `30`)
- `WEATHER_MAX_STALE_HOURS` (default `24`)
- `SOIL_MAX_STALE_HOURS` (default `24`)
- `SOIL_PH_MAX_STALE_DAYS` (default `30`)
- `IMAGE_STORAGE_BACKEND` (`local`)
- `LOCAL_IMAGE_STORAGE_DIR` (`./storage/leaf_images`)
- `MAX_LEAF_IMAGE_BYTES` (`5242880`)
- `LEAF_MODEL_DIR` (`../ml/model`)
- `RISK_MEDIUM_MIN` (`40.0`)
- `RISK_HIGH_MIN` (`70.0`)
- `MIN_AVAILABLE_WEIGHT_RATIO` (`0.5`)
- `ALERT_COOLDOWN_HOURS` (`24`)
- `SCHEDULER_INTERVAL_MINUTES` (`60`)

### Emulator Runtime Overrides (Backend Shell Only)
- `FIRESTORE_EMULATOR_HOST` (`127.0.0.1:8080`)
- `FIREBASE_AUTH_EMULATOR_HOST` (`127.0.0.1:9099` when testing Auth + Firestore emulators together)
- `GOOGLE_APPLICATION_CREDENTIALS` (`./secrets/firebase-adminsdk.json` — required by `firebase-admin` `firestore.client()` even in emulator mode if `gcloud` ADC is not set)
- `GOOGLE_CLOUD_PROJECT` (optional; defaults to `FIREBASE_PROJECT_ID` or `demo-cropguard`)

### Flutter Apps (`--dart-define`)
- `BACKEND_BASE_URL` (optional; Chrome defaults to `http://127.0.0.1:8000/api/v1`, Android emulator defaults to `http://10.0.2.2:8000/api/v1`)

---

## Step 1 — Terminal 1: Start Firebase Emulator (`Firestore` + `Auth`)

Ports configured in [firebase/firebase.json](firebase/firebase.json): Firestore `8080`, Auth `9099`, Emulator UI `4000`.

```bash
cd "/Users/harshwardhantushardangat/Documents/EDI FINAL/firebase"
./tests/node_modules/.bin/firebase emulators:start --only firestore,auth --project demo-cropguard
```

*(If `firebase` is installed globally on your PATH, `firebase emulators:start --only firestore,auth --project demo-cropguard` works too. For a Firestore-only emulator without Auth emulator, use `--only firestore`.)*

---

## Step 2 — Terminal 2: Seed Disease Rules & Start FastAPI Backend

1. Seed the 9 disease rules from `backend/app/seed/rules_template.json` into the running Firestore emulator:
   ```bash
   cd "/Users/harshwardhantushardangat/Documents/EDI FINAL/backend"
   FIRESTORE_EMULATOR_HOST=127.0.0.1:8080 GOOGLE_APPLICATION_CREDENTIALS=./secrets/firebase-adminsdk.json FIREBASE_PROJECT_ID=demo-cropguard .venv/bin/python scripts/seed_rules_firestore.py
   ```
   *(For live Cloud Firestore instead of the emulator, omit `FIRESTORE_EMULATOR_HOST` and use `.env` credentials: `.venv/bin/python scripts/seed_rules_firestore.py`.)*

2. Start `uvicorn` bound to `0.0.0.0:8000` (pointing at the running emulators):
   ```bash
   cd "/Users/harshwardhantushardangat/Documents/EDI FINAL/backend"
   FIRESTORE_EMULATOR_HOST=127.0.0.1:8080 FIREBASE_AUTH_EMULATOR_HOST=127.0.0.1:9099 GOOGLE_APPLICATION_CREDENTIALS=./secrets/firebase-adminsdk.json FIREBASE_PROJECT_ID=demo-cropguard .venv/bin/uvicorn app.main:app --host 0.0.0.0 --port 8000
   ```
   *(To run against live Firebase Auth + live Cloud Firestore using `backend/.env`, omit the emulator env vars and run `.venv/bin/uvicorn app.main:app --host 0.0.0.0 --port 8000`.)*

3. Confirm backend readiness:
   ```bash
   curl -s http://127.0.0.1:8000/api/v1/health
   ```

---

## Step 3 — Terminal 3: Start the Farmer App (`app/`)

1. Prepare packages & localization files (`EN`/`MR`/`HI`):
   ```bash
   cd "/Users/harshwardhantushardangat/Documents/EDI FINAL/app"
   flutter pub get
   flutter gen-l10n
   ```

2. Run on Chrome (Web):
   ```bash
   flutter run -d chrome
   ```
   *Or on an Android emulator:*
   ```bash
   flutter run -d android
   ```
   *Or on a physical Android phone on the same Wi-Fi (replace `<LAPTOP_LAN_IP>` from `ipconfig getifaddr en0`):*
   ```bash
   flutter run -d android --dart-define=BACKEND_BASE_URL=http://<LAPTOP_LAN_IP>:8000/api/v1
   ```

---

## Step 4 — Terminal 4: Start the Admin Web Dashboard (`admin/`)

1. Grant your Firebase user UID the `admin` custom claim (live Firebase):
   ```bash
   cd "/Users/harshwardhantushardangat/Documents/EDI FINAL/backend"
   .venv/bin/python scripts/set_admin_claim.py --uid <YOUR_FIREBASE_UID>
   ```
   Then sign out and sign back in so the ID token refreshes with `admin: true`.

2. Start the Admin Dashboard in Chrome:
   ```bash
   cd "/Users/harshwardhantushardangat/Documents/EDI FINAL/admin"
   flutter pub get
   flutter run -d chrome
   ```
