# CropGuard Database & Storage Schema

CropGuard uses **Cloud Firestore** (Spark free tier) for structured data and a **pluggable backend image store** (`ImageStorageInterface` in FastAPI, defaulting to local disk storage) for leaf images—no Firebase Storage bucket is required.

---

## 1. Cloud Firestore Collections

### `users/{uid}`
Created on first Google Sign-In via Firebase Authentication.

| Field | Type | Notes |
| :--- | :--- | :--- |
| `uid` | `string` | Firebase Auth UID |
| `email` | `string` | Google account email |
| `displayName` | `string` | Farmer or admin name from Google Sign-In |
| `photoUrl` | `string \| null` | Optional Google profile URL |
| `role` | `string` | `"farmer"` or `"admin"` (paired with Custom Claim `admin: true`) |
| `language` | `string` | `"en"`, `"mr"`, or `"hi"` |
| `fcmTokens` | `string[]` | Registered Android FCM device tokens |
| `createdAt` | `timestamp` | Server timestamp |
| `updatedAt` | `timestamp` | Server timestamp |

---

### `farms/{farmId}`
Each farm belongs to a single `ownerUid`.

| Field | Type | Notes |
| :--- | :--- | :--- |
| `ownerUid` | `string` | References `users/{uid}` |
| `name` | `string` | Farm / plot label |
| `crop` | `string` | `"cotton"`, `"onion"`, `"turmeric"`, or `"groundnut"` |
| `sowingDate` | `string` | ISO date `YYYY-MM-DD` (used to compute crop stage) |
| `district` | `string` | Maharashtra district name |
| `latitude` | `number` | WGS84 latitude |
| `longitude` | `number` | WGS84 longitude |
| `soilNpk` | `map` | `{ n: number\|null, p: number\|null, k: number\|null, updatedAt: timestamp\|null }` from Soil Health Card |
| `pairedDeviceId` | `string \| null` | Linked ESP32 `deviceId` |
| `lastAlertSentAtByDisease` | `map<string, timestamp>` | Tracks last High-risk push alert per `diseaseId` for 24-hour deduplication |
| `active` | `boolean` | Included in scheduled risk checks when `true` |
| `createdAt` | `timestamp` | Server timestamp |
| `updatedAt` | `timestamp` | Server timestamp |

---

### `devices/{deviceId}`
Provisioned by Admin; authenticates ESP32 uploads using `X-Device-Id` + `X-Device-Key` (hashed with SHA-256).

| Field | Type | Notes |
| :--- | :--- | :--- |
| `deviceId` | `string` | Unique hardware identifier (e.g., `esp32-mh-001`) |
| `farmId` | `string \| null` | Paired farm ID |
| `ownerUid` | `string \| null` | Owner farmer UID |
| `apiKeyHash` | `string` | SHA-256 hex digest of per-device secret key |
| `status` | `string` | `"active"` or `"revoked"` |
| `firmwareVersion` | `string` | e.g., `"1.0.0"` |
| `ntpSyncedLastSeen` | `boolean` | Whether last payload carried valid NTP-synced `recordedAt` |
| `lastSeenAt` | `timestamp \| null` | Last successful backend contact |
| `lastReadingAt` | `timestamp \| null` | Timestamp of last accepted sensor reading |
| `createdAt` | `timestamp` | Server timestamp |

---

### `farms/{farmId}/readings/{readingId}`
Time-series soil readings from paired ESP32 (soil moisture only), manual farmer entry (moisture and/or pH), or simulated soil sensor mode (no temperature, humidity, or ESP32 pH hardware).

| Field | Type | Notes |
| :--- | :--- | :--- |
| `source` | `string` | `"esp32"`, `"manual"`, or `"simulated"` |
| `deviceId` | `string \| null` | Present when `source == "esp32"` |
| `soilMoisturePct` | `number \| null` | Valid range `0` to `100` % (expires after 24 hours) |
| `soilPh` | `number \| null` | Valid range `0` to `14`; entered manually (never accepted from ESP32; expires after 30 days) |
| `recordedAt` | `timestamp` | NTP-synced capture time from ESP32 (or farmer/simulator submission time) |
| `receivedAt` | `timestamp` | Backend ingestion server timestamp |

---

### `farms/{farmId}/leaf_images/{imageId}`
Metadata for leaf photos stored via the backend `ImageStorageInterface`.

| Field | Type | Notes |
| :--- | :--- | :--- |
| `ownerUid` | `string` | Farmer UID (used for owner/admin download checks) |
| `farmId` | `string` | Parent farm ID |
| `crop` | `string` | Crop declared at capture time |
| `storageBackend` | `string` | e.g., `"local"` (or `"s3"` / `"gcs"` later) |
| `storageKey` | `string` | Relative storage key (never exposed as raw OS path) |
| `contentType` | `string` | `"image/jpeg"` or `"image/png"` |
| `sizeBytes` | `number` | File size in bytes |
| `analysis` | `map \| null` | `{ status: "accepted"\|"rejected", predictedLabel, confidence, modelVersion, reason }` |
| `createdAt` | `timestamp` | Server timestamp |

---

### `farms/{farmId}/assessments/{assessmentId}`
Full explainable risk evaluation output.

| Field | Type | Notes |
| :--- | :--- | :--- |
| `crop` | `string` | Evaluated crop |
| `cropStage` | `string` | Derived from `sowingDate` |
| `triggeredBy` | `string` | `"manual"` or `"scheduled"` |
| `weatherSnapshot` | `map` | `{ source: "Weather API", status: "live"\|"cached"\|"unavailable", error, tempC, humidityPct, rain24hMm, forecastMaxHumidityPct, forecastRainMm, fetchedAt, cached, stale }` |
| `sensorSnapshot` | `map` | `{ status, soilMoisturePct, soilPh, recordedAt, source, moisture: { value, source, recordedAt, ageMinutes, status, expired }, ph: { value, source, recordedAt, ageMinutes, status, expired } }` |
| `npkSnapshot` | `map` | `{ n, p, k, updatedAt }` |
| `insectReports` | `map<string, string>` | `{ pestId: "none" \| "low" \| "high" }` |
| `leafImageId` | `string \| null` | References `farms/{farmId}/leaf_images/{imageId}` |
| `results` | `array<map>` | Per-disease breakdown: `diseaseId`, `diseaseNames`, `ruleId`, `verifiedRule`, `score`, `level`, `dataCompletenessPct`, `availableWeight`, `totalWeight`, `matched[]`, `unmatched[]`, `missing[]`, `preventiveActions[]` |
| `highestLevel` | `string` | `"low"`, `"medium"`, `"high"`, or `"insufficient_data"` |
| `createdAt` | `timestamp` | Server timestamp |

---

### `farms/{farmId}/alerts/{alertId}`
Only generated when `level == "high"`, **`verifiedRule == true`**, and no alert for the same `(farmId, diseaseId)` was sent in the last **24 hours**.

| Field | Type | Notes |
| :--- | :--- | :--- |
| `assessmentId` | `string` | Triggering assessment ID |
| `diseaseId` | `string` | Disease identifier |
| `ruleId` | `string` | Verified rule ID |
| `verifiedRule` | `boolean` | Always `true` for pushed alerts |
| `score` | `number` | Risk score (70–100) |
| `level` | `string` | `"high"` |
| `sentAt` | `timestamp` | Server timestamp |
| `read` | `boolean` | Marked read in Farmer app Alerts screen |

---

### `disease_rules/{ruleId}`
Example ID: `cotton__bacterial_blight`.

| Field | Type | Notes |
| :--- | :--- | :--- |
| `crop` | `string` | `"cotton"`, `"onion"`, `"turmeric"`, or `"groundnut"` |
| `diseaseId` | `string` | Machine identifier |
| `names` | `map` | `{ en: string, mr: string, hi: string }` |
| `verified` | `boolean` | `false` until cited values are entered & verified by admin |
| `source` | `string` | Academic / ICAR / MPKV citation (`""` while unverified) |
| `parameters` | `array<map>` | `{ key, label: {en, mr, hi}, unit, type: "numeric"\|"categorical", min, max, favourableValues, weight, source, verified, notes }` |
| `preventiveActions` | `array<map>` | `[{ en, mr, hi }]` |
| `updatedByUid` | `string \| null` | Admin UID |
| `updatedAt` | `timestamp` | Server timestamp |

---

### `weather_cache/{gridKey}`
Keyed by rounded coordinates (e.g., `18.52_73.86`) to stay well within OpenWeatherMap free-tier limits.

| Field | Type | Notes |
| :--- | :--- | :--- |
| `lat` | `number` | Rounded latitude |
| `lon` | `number` | Rounded longitude |
| `current` | `map` | Current temp, humidity, rain, description |
| `forecastSummary` | `map` | 48h forecast min/max temp, max humidity, total rain |
| `fetchedAt` | `timestamp` | When OpenWeatherMap responded |
| `expiresAt` | `timestamp` | `fetchedAt + WEATHER_CACHE_TTL_MINUTES` |

---

## 2. Backend Leaf Image Storage (`ImageStorageInterface`)

- **Interface**: `ImageStorageInterface` with `save(uid, farm_id, image_id, content_bytes, ext)`, `load(storage_key)`, and `delete(storage_key)`.
- **Default Implementation**: `LocalImageStore` saving files under `LOCAL_IMAGE_STORAGE_DIR/{uid}/{farm_id}/{image_id}.{ext}` (ignored by Git).
- **Access Control**: Clients never access files directly by path; all reads go through `GET /api/v1/farms/{farmId}/leaf-images/{imageId}` after verifying Firebase ID token (`uid == farm.ownerUid` or `admin: true` claim).
