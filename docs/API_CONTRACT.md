# CropGuard REST API Contract (`/api/v1`)

Base URL (local dev): `http://localhost:8000/api/v1`

## Authentication
- **User / Admin endpoints**: `Authorization: Bearer <Firebase_ID_Token>` (from Firebase Google Sign-In).
  - Farmers may access only resources where `farm.ownerUid == token.uid`.
  - Admin endpoints require custom claim `admin == true`.
- **ESP32 Sensor ingest**:
  - `X-Device-Id: <deviceId>`
  - `X-Device-Key: <rawDeviceKey>` (validated against SHA-256 `apiKeyHash` in `devices/{deviceId}`, `status == "active"`).

---

## Endpoints

### 1. Health
- **`GET /health`** *(Public)*
  - `200 OK`:
    ```json
    {
      "status": "ok",
      "service": "cropguard-api",
      "version": "0.1.0",
      "environment": "development"
    }
    ```

### 2. User Profile & FCM
- **`POST /users/me/sync`** *(Authenticated)*
  - Syncs `email`, `displayName`, `photoUrl`, `language` (`en|mr|hi`), and optional `fcmToken` after Google Sign-In.
  - `200 OK`: `{ "uid": "...", "role": "farmer", "language": "en" }`

### 3. Farms
- **`GET /farms`** *(Farmer)* -> List farms owned by `uid`.
- **`POST /farms`** *(Farmer)*
  - Body: `{ "name": "Plot A", "crop": "cotton", "sowingDate": "2026-06-20", "district": "Jalgaon", "latitude": 21.0077, "longitude": 75.5626, "soilNpk": { "n": 180, "p": 22, "k": 210 } }`
  - `201 Created`: Farm document with `farmId`.
- **`PATCH /farms/{farmId}`** *(Farmer owner)* -> Update crop, sowingDate, location, or `soilNpk`.
- **`POST /farms/{farmId}/pair-device`** *(Farmer owner)*
  - Body: `{ "deviceId": "esp32-mh-001", "deviceKey": "<rawKey>" }`
  - Verifies device key and links device to farm.

### 4. Sensor Readings (ESP32, Manual, and Simulated — Soil Only)
All sensor sources provide **soil moisture and soil pH only**. Air temperature, humidity, and rainfall always come from the OpenWeatherMap Weather API.

- **`POST /sensors/ingest`** *(Device Key Auth)*
  - Body (`extra="forbid"` — rejects temperature/humidity fields):
    ```json
    {
      "soilMoisturePct": 64.0,
      "soilPh": 6.4,
      "recordedAt": "2026-12-08T08:30:00Z",
      "firmwareVersion": "1.0.0"
    }
    ```
  - Validations (returns `422 Unprocessable Entity` on invalid data):
    - At least one of `soilMoisturePct` or `soilPh` required
    - `soilMoisturePct`: `0.0 .. 100.0`
    - `soilPh`: `0.0 .. 14.0`
    - `recordedAt`: Must be valid ISO-8601 UTC timestamp synced via NTP (rejects unsynced epoch dates prior to `2025-01-01T00:00:00Z`).
  - `201 Created`: `{ "readingId": "...", "farmId": "...", "source": "esp32", "recordedAt": "..." }`

- **`POST /farms/{farmId}/readings/manual`** *(Farmer owner)*
  - Body: `{ "soilMoisturePct": 60.0, "soilPh": 6.5 }`
  - `201 Created`: `{ "readingId": "...", "farmId": "...", "source": "manual", "recordedAt": "..." }`

- **`POST /farms/{farmId}/readings/simulated`** *(Farmer owner)*
  - Uses the same soil-only validation and storage pipeline as ESP32/manual ingest for hardware-free demos.
  - Body: `{ "soilMoisturePct": 62.0, "soilPh": 6.6 }`
  - `201 Created`: `{ "readingId": "...", "farmId": "...", "source": "simulated", "recordedAt": "..." }`

- **`GET /farms/{farmId}/readings/latest`** *(Farmer owner)*
  - `200 OK`: Latest reading with `recordedAt`, `receivedAt`, `source`, and `ageMinutes`.

### 5. Risk Assessment, History & Alerts
- **`POST /farms/{farmId}/assess`** *(Farmer owner)*
  - Body:
    ```json
    {
      "insectReports": { "bollworm": "low", "whitefly": "none" },
      "leafImageId": null
    }
    ```
  - Fetches cached/live OpenWeatherMap weather + latest soil reading + farm NPK + crop stage + seasonal pest defaults + optional leaf analysis -> runs Python Risk Fusion Engine -> saves assessment.
  - Air temperature, humidity, and rainfall are read **only** from OpenWeatherMap (`weatherSnapshot`). If OpenWeatherMap fails and no cached weather exists, temperature, humidity, and rainfall are left `null` and marked `"missing"` (excluded from the score, never treated as safe).
  - **Push alert rule**: Sends FCM alert ONLY if `level == "high"` **and** `verifiedRule == true` **and** no alert was sent for `(farmId, diseaseId)` in the past `24` hours.
  - `201 Created`: Full `AssessmentResponse` with `weatherSnapshot` (`source`, `status`, `fetchedAt`, `cached`, `stale`), `sensorSnapshot` (`soilMoisturePct`, `soilPh`, `recordedAt`, `source`), and `results[]`.

- **`GET /farms/{farmId}/assessments?limit=20`** *(Farmer owner)* -> Chronological assessment history for trend charts.
- **`GET /farms/{farmId}/alerts`** *(Farmer owner)* -> List alerts for farm.
- **`PATCH /farms/{farmId}/alerts/{alertId}/read`** *(Farmer owner)* -> Mark alert as read.

### 6. Leaf Image Upload & CNN Analysis (No Firebase Storage)
- **`POST /farms/{farmId}/leaf-analyze`** *(Farmer owner, `multipart/form-data`)*
  - Form fields: `file` (JPEG/PNG, max 5 MB), `crop` (`cotton|onion|turmeric|groundnut`).
  - Stores image via `ImageStorageInterface` (`backend/storage/leaf_images/...` by default), writes metadata doc under `farms/{farmId}/leaf_images/{imageId}`, runs MobileNetV3/EfficientNet-B0 inference (Phase 6).
  - Rejects low-confidence or unsupported crop images (`accepted: false`, `reason: "low_confidence" | "unsupported_image"`).
  - `201 Created`:
    ```json
    {
      "imageId": "...",
      "accepted": false,
      "predictedLabel": null,
      "confidence": 0.42,
      "modelVersion": "mobilenetv3-v1",
      "reason": "low_confidence"
    }
    ```

- **`GET /farms/{farmId}/leaf-images/{imageId}`** *(Farmer owner or Admin claim)*
  - Streams image bytes after verifying ownership or `admin == true` custom claim.

### 7. Disease Rules & Admin Endpoints
- **`GET /rules?crop=cotton`** *(Authenticated)* -> Returns disease rules including `verified` and `source`.
- **`PUT /admin/rules/{ruleId}`** *(Admin claim)* -> Update parameters, weights, `source`, `verified` flag, and multilingual preventive actions.
- **`GET /admin/overview`** *(Admin claim)* -> Farm counts, high-risk farms, active/stale device counts.
- **`GET /admin/analytics`** *(Admin claim)* -> Aggregated risk counts by crop, disease, and district.
- **`GET /admin/devices`** *(Admin claim)* -> List devices & `lastSeenAt`.
- **`POST /admin/devices`** *(Admin claim)* -> Provision new `deviceId` and return raw `deviceKey` once.
- **`POST /admin/devices/{deviceId}/revoke`** *(Admin claim)* -> Revoke device key.
