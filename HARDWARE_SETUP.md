# CropGuard — ESP32 Hardware Setup Guide (`HARDWARE_SETUP.md`)

Derived directly from [cropguard_esp32.ino](firmware/cropguard_esp32/cropguard_esp32.ino), [secrets.h.example](firmware/cropguard_esp32/secrets.h.example), [firmware/README.md](firmware/README.md), [sensors.py](backend/app/routers/sensors.py), and [firebase_auth.py](backend/app/auth/firebase_auth.py).

> **Scope note:** The ESP32 node reads **soil moisture only** (`soilMoisturePct`, `0–100%`). Soil pH is entered manually by the farmer (`0–14`), and weather (`air_temp_c`, `air_humidity_pct`, `rain_24h_mm`, forecasts) comes from OpenWeatherMap + Open-Meteo on the backend.

---

## 1. Sensor Pin & Wiring Table

Firmware pin constant in `cropguard_esp32.ino`:
- `const int SOIL_MOISTURE_PIN = 34;` (`GPIO 34` / `ADC1_CH6`, 12-bit `analogReadResolution(12)`, `ADC_11db` full `0–3.3V` input range; safe to sample alongside Wi-Fi, unlike `ADC2`).

| Resistive LM393 Sensor Pin | ESP32 DevKit Pin | Purpose |
| :--- | :--- | :--- |
| **VCC** | **3V3** | Keeps `AO` output within ESP32's safe `3.3V` ADC range |
| **GND** | **GND** | Shared ground |
| **AO** | **GPIO 34** (`ADC1_CH6`) | Analog soil moisture voltage read across `10` averaged samples (`15 ms` spacing) |
| **DO** | *(Not connected)* | Leave digital comparator output unused |

---

## 2. Backend LAN Binding (`--host 0.0.0.0`)

An ESP32 on Wi-Fi cannot reach `127.0.0.1` on your laptop. Both laptop and ESP32 must share the same **2.4 GHz** Wi-Fi network, and `uvicorn` must bind `0.0.0.0`:

1. Find your laptop's LAN IP:
   - **macOS (Wi-Fi):** `ipconfig getifaddr en0`
   - **Linux:** `hostname -I`
   - **Windows:** `ipconfig` (`IPv4 Address` under Wi-Fi adapter)
2. Start the backend listening on all interfaces (`0.0.0.0`):
   ```bash
   cd "/Users/harshwardhantushardangat/Documents/EDI FINAL/backend"
   .venv/bin/uvicorn app.main:app --host 0.0.0.0 --port 8000
   ```
   Ensure incoming connections to TCP port `8000` are permitted in your OS firewall.

---

## 3. Provision a Device & Configure `secrets.h`

1. Provision a per-device credential in Firestore (or Emulator):
   ```bash
   cd "/Users/harshwardhantushardangat/Documents/EDI FINAL/backend"
   .venv/bin/python scripts/provision_device.py --device-id esp32-mh-001
   ```
   *(Store/note the printed raw `deviceKey`; Firestore stores only its SHA-256 hash.)*

2. Pair `esp32-mh-001` with your farm inside the Farmer App under **Sensor & Soil Entry -> Pair ESP32 Sensor**.

3. Create `firmware/cropguard_esp32/secrets.h` (gitignored, never commit) from `secrets.h.example`:
   ```bash
   cp firmware/cropguard_esp32/secrets.h.example firmware/cropguard_esp32/secrets.h
   ```
   Required preprocessor variables in `secrets.h` (placeholders only):
   ```cpp
   #pragma once

   #define WIFI_SSID "your-2.4ghz-wifi-ssid"
   #define WIFI_PASSWORD "your-wifi-password"
   #define BACKEND_INGEST_URL "https://cropguard-api-dlhw.onrender.com/api/v1/sensors/ingest"
   #define DEVICE_ID "esp32-mh-001"
   #define DEVICE_API_KEY "paste-provisioned-device-key-here"
   ```

---

## 4. Ingest Endpoint Contract, Headers & Authentication

- **URL:** `POST https://cropguard-api-dlhw.onrender.com/api/v1/sensors/ingest` *(or `http://<LAPTOP_LAN_IP>:8000/api/v1/sensors/ingest` locally)*
- **Headers:**
  - `Content-Type: application/json`
  - `X-Device-Id: <DEVICE_ID>`
  - `X-Device-Key: <DEVICE_API_KEY>`
- **Auth Verification (`firebase_auth.py`):** Compares `sha256(X-Device-Key)` using `hmac.compare_digest` against Firestore `devices/{deviceId}.apiKeyHash`, verifies `status == "active"`, and requires a non-empty `farmId` (device must be paired).
- **JSON Request Body (`SensorIngestRequest` in `schemas.py`):**
  ```json
  {
    "soilMoisturePct": 58.5,
    "recordedAt": "2026-12-09T15:00:00Z",
    "firmwareVersion": "1.0.0"
  }
  ```
  - `soilMoisturePct`: `0.0–100.0` (firmware clamps before sending; backend rejects out-of-range).
  - Any `soilPh` field in `/sensors/ingest` is rejected (`422`, `extra="forbid"`).
  - `recordedAt`: NTP-synced timezone-aware ISO-8601 UTC timestamp (`>= 2025-01-01`). Firmware syncs via `pool.ntp.org` / `time.nist.gov` and buffers up to `10` failed uploads (`retryQueue`) when Wi-Fi/backend drops.

---

## 5. Dry & Wet Calibration Constants

Located in [cropguard_esp32.ino](firmware/cropguard_esp32/cropguard_esp32.ino#L27-L29):
```cpp
const int MOISTURE_RAW_DRY = 3800; // Open dry air default (0% moisture)
const int MOISTURE_RAW_WET = 1500; // Clean water immersion default (100% moisture)
```

Calibration steps:
1. Upload the sketch and open Serial Monitor at **`115200` baud**.
2. **Dry calibration (`MOISTURE_RAW_DRY`, default `3800`):** Wipe the two probe forks dry, hold the probe in open air (away from skin/metal), and record the steady `[SENSOR] Raw ADC avg=...` value (typically `3400–4095`).
3. **Wet calibration (`MOISTURE_RAW_WET`, default `1500`):** Dip **only** the metal sensing forks into clean tap water (keep the top solder pads, wires, and LM393 module dry) and record the steady lower integer value (typically `1000–2000`; wet reads lower than dry).
4. Update `MOISTURE_RAW_DRY` and `MOISTURE_RAW_WET` at lines `28–29` of `cropguard_esp32.ino`, re-flash, and verify Serial prints `~0%` in dry air and `~100%` in water (`POST_INTERVAL_MS = 30000` every 30s for testing).

---

## 6. `arduino-cli` Build & Flash Commands

*(Note: `~/.local/bin/arduino-cli` v1.6.0 and `esp32:esp32@4.0.0` are installed on this Mac and compiled `cropguard_esp32.ino` with `0` errors; physical board flashing & calibration require connecting your ESP32 over USB. Arduino IDE with **ESP32 Dev Module** is an equivalent option.)*

```bash
# 1. Check installed CLI + connected USB serial port
~/.local/bin/arduino-cli version
~/.local/bin/arduino-cli board list

# 2. Compile & upload firmware (after creating firmware/cropguard_esp32/secrets.h)
~/.local/bin/arduino-cli compile --fqbn esp32:esp32:esp32 firmware/cropguard_esp32
~/.local/bin/arduino-cli upload -p <SERIAL_PORT> --fqbn esp32:esp32:esp32 firmware/cropguard_esp32

# 3. Watch Serial calibration & HTTP POST logs
~/.local/bin/arduino-cli monitor -p <SERIAL_PORT> -c baudrate=115200
```

---

## 7. `curl` Command to Simulate an ESP32 Reading

After provisioning and pairing `esp32-mh-001` to a farm, test the Render API before flashing:

```bash
curl -i -X POST https://cropguard-api-dlhw.onrender.com/api/v1/sensors/ingest \
  -H "Content-Type: application/json" \
  -H "X-Device-Id: esp32-mh-001" \
  -H "X-Device-Key: <DEVICE_API_KEY>" \
  -d '{"soilMoisturePct": 58.5, "recordedAt": "2026-12-10T04:00:00Z", "firmwareVersion": "1.0.0"}'
```

Expected response: `201 Created` returning `{"readingId":"...","farmId":"...","source":"esp32","recordedAt":"2026-12-09T15:00:00+00:00"}`.
