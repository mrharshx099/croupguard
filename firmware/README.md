# CropGuard ESP32 Firmware (`firmware/`)

Phase 5 will implement the full wiring diagram, calibration steps, and Arduino firmware for soil moisture sensing only (soil pH is entered manually by the farmer from their Soil Health Card; air temperature, humidity, and rainfall come from the OpenWeatherMap Weather API):
- **Capacitive Soil Moisture Sensor** (ESP32 ADC1 — `soilMoisturePct` `0–100%`)
- **NTP time synchronization** (`configTime`) so every reading carries an accurate UTC `recordedAt` timestamp
- **Per-device API key** (`X-Device-Id` + `X-Device-Key`) and offline retry buffering
