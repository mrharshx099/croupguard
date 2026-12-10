# CropGuard ESP32 Firmware (`firmware/`)

Soil-moisture-only node for Phase 5 (`cropguard_esp32/cropguard_esp32.ino`).
- **ESP32 measures soil moisture only** (`soilMoisturePct`, `0–100%`).
- **Soil pH** is entered manually by the farmer in the CropGuard app (from Soil Health Card, valid 30 days).
- **Air temperature, humidity, and rainfall** come from OpenWeatherMap in the backend.

---

## 1. Parts List
1. **ESP32 DevKit** (30-pin or 38-pin Wi-Fi + Bluetooth board)
2. **Resistive Soil Moisture Sensor + LM393 Comparator Module** (using `AO` analog output only; ignore `DO`)
3. **3 female-to-female jumper wires** (+ 2 wires connecting probe fork to LM393 module, and USB data cable for flashing)

---

## 2. Wiring Table

| LM393 Module Pin | ESP32 Pin | Notes |
| :--- | :--- | :--- |
| **VCC** | **3V3** | Power at `3.3V` so `AO` stays safely within ESP32's `3.3V` ADC range |
| **GND** | **GND** | Common ground |
| **AO** | **GPIO 34** (`ADC1_CH6`) | Input-only ADC1 pin (safe while Wi-Fi is active; never use ADC2 pins) |
| **DO** | *(Not connected)* | Leave digital comparator output unused |

---

## 3. Find Your Laptop's LAN IP & Run Backend on `0.0.0.0`

The ESP32 cannot reach `127.0.0.1` or `localhost` on your laptop — both the ESP32 and your laptop must be on the **same 2.4 GHz Wi-Fi network**, and the backend must listen on `0.0.0.0`.

1. **Find your laptop's LAN IP**:
   - **macOS (Wi-Fi)**:
     ```bash
     ipconfig getifaddr en0
     ```
   - **Windows (Command Prompt)**:
     ```cmd
     ipconfig
     ```
     Look for `IPv4 Address` under your Wireless LAN adapter (e.g. `192.168.1.50`).
   - **Linux**:
     ```bash
     hostname -I
     ```

2. **Start the FastAPI backend listening on all interfaces (`0.0.0.0`)**:
   ```bash
   cd backend
   .venv/bin/uvicorn app.main:app --host 0.0.0.0 --port 8000
   ```
   Confirm macOS/Windows firewall allows incoming connections on port `8000`.

---

## 4. Provision a Device Key & Configure `secrets.h`

1. Generate a real `deviceId` and one-time secret `deviceKey` in Firestore:
   ```bash
   cd backend
   .venv/bin/python scripts/provision_device.py --device-id esp32-mh-001
   ```
   *(Or call `POST /api/v1/admin/devices` with an admin token once admin access is set up.)*
2. Pair the device to your farm in the Flutter app:
   Open **Sensor & Soil Entry** -> **Pair ESP32 Sensor** -> enter `esp32-mh-001` and the printed `deviceKey`.
3. Create your local secrets file (ignored by Git):
   ```bash
   cp firmware/cropguard_esp32/secrets.h.example firmware/cropguard_esp32/secrets.h
   ```
   Edit `firmware/cropguard_esp32/secrets.h` with your **2.4 GHz** Wi-Fi SSID/password, your Render API ingest URL (`https://cropguard-api-dlhw.onrender.com/api/v1/sensors/ingest` — or `http://<LAPTOP_LAN_IP>:8000/api/v1/sensors/ingest` locally), `DEVICE_ID`, and `DEVICE_API_KEY`.

---

## 5. Step-by-Step Calibration (`CALIBRATION_MODE` — Dry Air, Then Water)

Resistive LM393 soil moisture probes vary slightly by unit and water conductivity, so calibrate quickly with **`CALIBRATION_MODE`**:

1. **Enable `CALIBRATION_MODE`:**
   - In `cropguard_esp32.ino`, set `const bool CALIBRATION_MODE = true;` (this prints raw ADC every **2 seconds** and disables HTTP POSTs).
   - Flash the sketch (`arduino-cli` or Arduino IDE -> **ESP32 Dev Module**) and open **Serial Monitor** at **115200 baud**.
2. **Dry air reading (`MOISTURE_RAW_DRY`, default `3800`):**
   - Wipe the two probe forks completely dry and hold the probe in open dry air (away from your hand/metal table).
   - Wait for 2–3 `[CALIBRATION] Raw ADC avg=...` lines and record the steady high integer (typically `3400–4095`).
3. **Wet water reading (`MOISTURE_RAW_WET`, default `1500`):**
   - Dip ONLY the two metal soil-sensing prongs into a glass of clean tap water (**never wet the top solder pads, jumper wires, or LM393 comparator board**).
   - Wait for 2–3 `[CALIBRATION] Raw ADC avg=...` lines and record the steady lower integer (typically `1000–2000`; wet reads lower than dry).
4. **Update constants & switch back to normal upload mode:**
   - Put your measured integers into `MOISTURE_RAW_DRY` and `MOISTURE_RAW_WET` in `cropguard_esp32.ino`.
   - Set `const bool CALIBRATION_MODE = false;` and re-upload. Verify dry air shows `~0.0%`, water shows `~100.0%`, and HTTP POST returns `201`.
