# CropGuard — Cloud Deployment Guide (`DEPLOY.md`)

> [!IMPORTANT]
> **Status:** Both Flutter web frontends (**Farmer App** and **Admin Dashboard**) are configured for Firebase Hosting multisite deployment (`https://cropguard-6f5d3.web.app` and `https://cropguard-6f5d3-admin.web.app`). The **Python FastAPI backend** includes [`render.yaml`](render.yaml) and [`backend/Dockerfile`](backend/Dockerfile), but requires your Render/Railway/Cloud Run login and secret keys to publish a live backend URL.

---

## 1. Recommended Option for a Student Demo: **Render (Web Service)**

For a B.Tech project demonstration and viva, **Render** is the recommended platform among Render, Railway, and Google Cloud Run:
1. **No GCP billing card required for basic demo:** Keeps the Firebase project (`cropguard-6f5d3`) on the **free Spark plan** without enabling Google Cloud billing just to run Cloud Run.
2. **Native Secret Files support:** You can upload your Firebase service-account JSON (`FIREBASE_CREDENTIALS_PATH`) via Render's **Secret Files** UI instead of base64-encoding keys into env vars.
3. **Simple Python 3.12 deployment:** Runs directly from `backend/requirements.txt` and `uvicorn app.main:app --host 0.0.0.0 --port $PORT` (plus an easy **Render Static Site** or **Firebase Hosting** deploy for `admin/`).
4. **Honest trade-off to know for viva:** Render's **Free** Web Service spins down after `15` minutes without incoming HTTP traffic (which pauses the in-process `APScheduler` hourly check until woken, and wipes ephemeral container disk). For continuous background scheduling and persistent uploads in production, upgrade to **Render Starter** + persistent disk or swap `LocalImageStore` to object storage.

---

## 2. Environment Variables Required (Names Only — Never Commit Values)

Set these in the hosting dashboard (corresponding to [backend/app/config.py](backend/app/config.py)):

### Backend Runtime Variables (`backend/`)
- `APP_ENV` (set `production`)
- `HOST` (`0.0.0.0`)
- `PORT` (provided automatically by Render/Railway/Cloud Run, e.g. `8000` or `8080`)
- `CORS_ALLOWED_ORIGINS` (comma-separated origins allowed by FastAPI CORS; defaults already include `https://cropguard-6f5d3.web.app`, `https://cropguard-6f5d3.firebaseapp.com`, `https://cropguard-6f5d3-admin.web.app`, and `https://cropguard-6f5d3-admin.firebaseapp.com`)
- `FIREBASE_CREDENTIALS_PATH` (path to mounted Firebase service account JSON secret file, e.g. `/etc/secrets/firebase-adminsdk.json` on Render)
- `FIREBASE_PROJECT_ID` (your Firebase project ID)
- `OPENWEATHER_API_KEY` (required for live weather; Open-Meteo `rain24hMm` needs no key)
- `WEATHER_CACHE_TTL_MINUTES` (default `30`)
- `WEATHER_MAX_STALE_HOURS` (default `24`)
- `SOIL_MAX_STALE_HOURS` (default `24`)
- `SOIL_PH_MAX_STALE_DAYS` (default `30`)
- `IMAGE_STORAGE_BACKEND` (`local` only if a persistent volume is attached, otherwise new `s3` / `r2` / `gcs` backend)
- `LOCAL_IMAGE_STORAGE_DIR` (mount path when using a persistent disk)
- `MAX_LEAF_IMAGE_BYTES` (default `5242880`)
- `LEAF_MODEL_DIR` (directory containing `model.onnx`, `model.onnx.data`, `labels.json`, `calibration.json`; if absent, `/leaf/analyze` falls back safely to `"Coming soon"`)
- `RISK_MEDIUM_MIN` (default `40.0`)
- `RISK_HIGH_MIN` (default `70.0`)
- `MIN_AVAILABLE_WEIGHT_RATIO` (default `0.5`)
- `ALERT_COOLDOWN_HOURS` (default `24`)
- `SCHEDULER_INTERVAL_MINUTES` (default `60`)

### Frontend Build-Time Define (`app/` and `admin/`)
- `BACKEND_BASE_URL` (passed via `--dart-define=BACKEND_BASE_URL=https://<your-backend-domain>/api/v1`)

---

## 3. Required Code / Asset Preparation Before Any Public Cloud Deploy

1. **Swap `LocalImageStore` for Cloud Object Storage:**
   - Currently [`get_image_store()`](backend/app/dependencies.py#L25-L33) only accepts `image_storage_backend == "local"` ([`LocalImageStore`](backend/app/storage/image_store.py#L40)).
   - On ephemeral cloud containers (Cloud Run, default Render Free, default Railway), local disk files are erased on redeploy or scale-to-zero.
   - **What to implement before production use:**
     1. Add an `ImageStorageInterface` subclass (for example `S3ImageStore` in `backend/app/storage/s3_image_store.py` pointing at **Cloudflare R2** free 10 GB tier or AWS S3/GCS) implementing `backend_name`, `save(...)`, `load(...)`, and `delete(...)` while keeping FastAPI's owner/admin access checks intact.
     2. Register `"s3"` (or `"gcs"`) in `get_image_store()` (`backend/app/dependencies.py`) and add `boto3` (or `google-cloud-storage`) plus bucket/key env variable names to `Settings`.
     3. *(Optional for single-instance Render/Railway demo)* Attach a persistent disk and point `LOCAL_IMAGE_STORAGE_DIR` to that mount path.
2. **Make `ml/model/` Available in the Cloud Image:**
   - `ml/model/model.onnx.data` (~16 MB) is ignored by `.gitignore` when model artifacts stay external, OR upload the 4 export files (`model.onnx`, `model.onnx.data`, `labels.json`, `calibration.json`) to your persistent volume / bucket at startup and point `LEAF_MODEL_DIR` there.
3. **Allow Your Public Frontend Origins in CORS & Firebase Auth:**
   - [`CORS_ALLOWED_ORIGINS`](backend/app/config.py#L18-L23) is read by [`CORSMiddleware`](backend/app/main.py#L66-L78) alongside localhost/127.0.0.1 and already includes `https://cropguard-6f5d3.web.app` and `https://cropguard-6f5d3-admin.web.app` by default.
   - Add any custom web domain (`.web.app` / `.firebaseapp.com` are normally pre-authorized, or verify under **Firebase Console -> Authentication -> Settings -> Authorized domains**) so Google Sign-In works in browsers.

---

## 4. Platform-Specific Steps

### Option A: **Render** *(Recommended for Student Demo — [`render.yaml`](render.yaml) Included)*
1. Push your repository to GitHub (`git push origin main`; confirm `.gitignore` still excludes `backend/.env`, `secrets/`, and `firmware/.../secrets.h`).
2. In Render, click **New -> Blueprint** (or **New -> Web Service**) and connect `github.com/mrharshx099/croupguard` (`render.yaml` pre-fills root directory `backend`, Python `3.12`, build/start commands, and `/api/v1/health` check).
3. Under **Environment -> Secret Files**, add `firebase-adminsdk.json` (paste JSON content) at `/etc/secrets/firebase-adminsdk.json` and confirm `FIREBASE_CREDENTIALS_PATH=/etc/secrets/firebase-adminsdk.json`.
4. Add `OPENWEATHER_API_KEY` (marked `sync: false` in `render.yaml`).
5. Confirm `GET https://<render-url>/api/v1/health` reports `firebaseConfigured: true` and `openweatherConfigured: true`.

### Option B: **Railway**
1. Click **New Project -> Deploy from GitHub repo** and set **Root Directory** to `backend` (Railway can use [`backend/Dockerfile`](backend/Dockerfile) directly).
2. Set start command (if not using Docker):
   ```bash
   uvicorn app.main:app --host 0.0.0.0 --port $PORT
   ```
3. Configure environment variables (`FIREBASE_PROJECT_ID`, `OPENWEATHER_API_KEY`, `CORS_ALLOWED_ORIGINS`, etc.). Attach a Railway Volume (`/data`) for `LOCAL_IMAGE_STORAGE_DIR=/data/leaf_images` and credentials.

### Option C: **Google Cloud Run**
1. [`backend/Dockerfile`](backend/Dockerfile) and [`backend/.dockerignore`](backend/.dockerignore) are already included cleanly (excluding `.env`, `secrets/`, and `.venv/`).
2. Build and deploy using Secret Manager (never bake secrets into the image):
   ```bash
   gcloud run deploy cropguard-api \
     --source ./backend \
     --region asia-south1 \
     --allow-unauthenticated \
     --memory 1Gi \
     --set-secrets="OPENWEATHER_API_KEY=openweather-key:latest,/secrets/firebase-adminsdk.json=firebase-sa:latest" \
     --set-env-vars="APP_ENV=production,FIREBASE_CREDENTIALS_PATH=/secrets/firebase-adminsdk.json,FIREBASE_PROJECT_ID=<your-project-id>"
   ```
3. **Important Cloud Run notes:**
   - Allocate at least `1Gi` memory so `onnxruntime` + `model.onnx.data` load cleanly.
   - Cloud Run containers scale to `0` when idle, so in-process `APScheduler` will NOT fire reliably; replace it with **Google Cloud Scheduler** calling an admin/internal endpoint on a cron schedule, and swap `LocalImageStore` to GCS (`ImageStorageInterface`) because Cloud Run disks are ephemeral.

---

## 5. Build & Deploy Farmer App (`cropguard-6f5d3`) & Admin Dashboard (`cropguard-6f5d3-admin`)

Configured multi-site Firebase Hosting targets in [firebase/firebase.json](firebase/firebase.json):
- `farmer` -> `https://cropguard-6f5d3.web.app` (`app/build/web`)
- `admin` -> `https://cropguard-6f5d3-admin.web.app` (`admin/build/web`)

*(When `BACKEND_BASE_URL` is omitted, both hosted web apps allow setting your live backend URL directly from the Login / Settings UI; once Render is live, rebuild with `--dart-define=BACKEND_BASE_URL=...` so that URL becomes the default for all users.)*

```bash
# Build Farmer Web + Admin Web against your deployed backend URL
cd app
flutter gen-l10n
flutter build web --release --dart-define=BACKEND_BASE_URL=https://<your-backend-domain>/api/v1

cd ../admin
flutter build web --release --dart-define=BACKEND_BASE_URL=https://<your-backend-domain>/api/v1

# Stage web bundles inside firebase/hosting/ and deploy both sites (Spark plan)
rm -rf ../firebase/hosting/farmer ../firebase/hosting/admin
mkdir -p ../firebase/hosting/farmer ../firebase/hosting/admin
cp -R ../app/build/web/. ../firebase/hosting/farmer/
cp -R ../admin/build/web/. ../firebase/hosting/admin/
cd ../firebase
./tests/node_modules/.bin/firebase deploy --only hosting --project cropguard-6f5d3

# Optional: Farmer Android APK
cd ../app
flutter build apk --release --dart-define=BACKEND_BASE_URL=https://<your-backend-domain>/api/v1
```
