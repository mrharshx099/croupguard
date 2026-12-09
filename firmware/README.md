# CropGuard ESP32 Firmware (`firmware/`)

Soil-moisture-only node for Phase 5 (`cropguard_esp32/cropguard_esp32.ino`).
- **ESP32 measures soil moisture only** (`soilMoisturePct`, `0–100%`).
- **Soil pH** is entered manually by the farmer in the CropGuard app (from Soil Health Card, valid 30 days).
- **Air temperature, humidity, and rainfall** come from OpenWeatherMap in the backend.

---

## 1. Parts List
1. **ESP32 DevKit** (30-pin or 38-pin Wi-Fi + Bluetooth board)
2. **Capacitive Soil Moisture Sensor** (v1.2 / v2.0, analog output, `3.3V` compatible)
3. **3 female-to-female jumper wires** (plus USB data cable to your laptop for flashing & Serial Monitor)

---

## 2. Wiring Table

| Capacitive Soil Moisture Sensor Pin | ESP32 Pin | Notes |
| :--- | :--- | :--- |
| **VCC** | **3V3** | Power at `3.3V` so `AOUT` never exceeds the ESP32 ADC limit |
| **GND** | **GND** | Common ground |
| **AOUT** (or `AUOT`) | **GPIO 34** (`ADC1_CH6`) | Input-only ADC1 pin (safe while Wi-Fi is active; never use ADC2 pins) |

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
   Edit `firmware/cropguard_esp32/secrets.h` with your **2.4 GHz** Wi-Fi SSID/password, your laptop LAN IP URL (`http://<LAPTOP_LAN_IP>:8000/api/v1/sensors/ingest`), `DEVICE_ID`, and `DEVICE_API_KEY`.

---

## 5. Step-by-Step Calibration (Dry Air, Then Water)

Capacitive soil moisture sensors vary slightly by unit and cable length, so calibrate before planting:

1. **Flash the sketch first**:
   - Open `firmware/cropguard_esp32/cropguard_esp32.ino` in Arduino IDE.
   - Select board **ESP32 Dev Module** and your USB serial port.
   - Upload the sketch and open **Serial Monitor** at **115200 baud**.
2. **Dry air reading (`MOISTURE_RAW_DRY`)**:
   - Wipe the sensor blade completely dry and hold it in open dry air (away from your hand/metal table).
   - Watch Serial output `[SENSOR] Raw ADC avg=...` for 2–3 readings and note the steady integer value (typically around `2900–3500`).
3. **Wet water reading (`MOISTURE_RAW_WET`)**:
   - Dip ONLY the lower soil-sensing blade into a glass of clean tap water up to the horizontal white line marked on the PCB (**never wet the top SMD components or connector**).
   - Watch Serial output for 2–3 readings and note the steady lower integer value (typically around `1100–1700`).
4. **Update constants & re-upload**:
   - Set `MOISTURE_RAW_DRY` and `MOISTURE_RAW_WET` near the top of `cropguard_esp32.ino`.
   - Re-upload the sketch. Verify Serial prints ~`0%` in dry air and ~`100%` in water (clamped `0–100%`).
