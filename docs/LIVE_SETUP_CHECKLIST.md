# Live Keys & Emulator Verification Checklist (Phase 3)

Follow these steps in order to verify Firebase Emulator security tests locally and then connect CropGuard to real Firebase (Spark free plan) + OpenWeatherMap.

---

## 1. Run Firestore Security Rule Tests (Firebase Emulator)

`firebase-tools` and `@firebase/rules-unit-testing` are already installed in `firebase/tests/`, but the Firestore Local Emulator requires **Java (JDK 21)**, which is not yet installed on this Mac.

1. Download and install **Eclipse Temurin JDK 21 (LTS)** for macOS (`aarch64` `.pkg` for Apple Silicon or `x64` `.pkg` for Intel) from:
   https://adoptium.net/temurin/releases/
2. Verify Java is available:
   ```bash
   java -version
   ```
3. Run the Firestore security rules test suite (`firebase/tests/security_rules.test.js`):
   ```bash
   cd firebase/tests
   npm test
   ```
   This verifies:
   - Farmer A can read their own farm, readings, assessments, leaf images, and mark alerts as read.
   - Farmer B is blocked from reading or modifying Farmer A's farm, readings, assessments, alerts, leaf image metadata, or devices.
   - Farmers cannot self-assign `admin` role or modify `disease_rules`.
   - Admin claim (`admin: true`) can read farms and edit `disease_rules`, while direct client reads on `weather_cache` stay blocked.

---

## 2. Create Your Firebase Project (Free Spark Plan)

1. Open https://console.firebase.google.com and create a project (keep it on the **Spark** free tier).
2. In **Authentication -> Sign-in method**, enable **Google** (we do NOT use Phone OTP).
3. In **Firestore Database**, create the database in Production mode (choose `asia-south1` / Mumbai for lowest latency in Maharashtra).
4. Deploy the security rules and indexes from `firebase/`:
   ```bash
   cd firebase
   npx firebase login
   npx firebase use --add   # select your Firebase project ID
   npx firebase deploy --only firestore:rules,firestore:indexes
   ```
5. Download a Service Account JSON key:
   - Firebase Console -> **Project Settings -> Service accounts -> Generate new private key**.
   - Save the file to `backend/secrets/firebase-adminsdk.json` (this path is ignored by `.gitignore` — **never commit it**).

---

## 3. Add Your OpenWeatherMap API Key & Backend `.env`

1. Sign up at https://openweathermap.org/api and copy a free-tier API key.
2. Create `backend/.env` from `.env.example`:
   ```bash
   cp .env.example backend/.env
   ```
3. Edit `backend/.env` and set:
   ```env
   FIREBASE_CREDENTIALS_PATH=./secrets/firebase-adminsdk.json
   FIREBASE_PROJECT_ID=your-actual-firebase-project-id
   OPENWEATHER_API_KEY=your-actual-openweathermap-key
   ```

---

## 4. Seed Rules, Grant Admin Claim & Verify Live

1. Seed the unverified rule template into your live Firestore (or Emulator):
   ```bash
   cd backend
   .venv/bin/python scripts/seed_rules_firestore.py
   ```
2. Grant `admin: true` custom claim to your admin Google account UID (after signing in once in Phase 4/7 or copying UID from Firebase Console -> Authentication):
   ```bash
   cd backend
   .venv/bin/python -c "
   from app.db.firebase_app import get_firebase_app
   from firebase_admin import auth
   app = get_firebase_app()
   auth.set_custom_user_claims('YOUR_ADMIN_UID', {'admin': True}, app=app)
   print('Admin claim set.')
   "
   ```
3. Start the live backend:
   ```bash
   cd backend
   .venv/bin/uvicorn app.main:app --reload
   ```
4. Check `http://127.0.0.1:8000/api/v1/health`:
   - Confirm `"firebaseConfigured": true` and `"openweatherConfigured": true`.
   - Open `http://127.0.0.1:8000/docs` to test endpoints with a real Firebase ID token (`Authorization: Bearer <token>`).
