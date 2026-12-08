# CropGuard ESP32 Firmware (`firmware/`)

Phase 5 will implement the full wiring diagram, calibration steps, and Arduino firmware for soil sensing only (air temperature, humidity, and rainfall come from the OpenWeatherMap Weather API):
- **Capacitive Soil Moisture Sensor** (ESP32 ADC1)
- **Analog pH Sensor** (protected with a resistor voltage divider / clamping so ADC1 input never exceeds **3.3V**)
- **NTP time synchronization** (`configTime`) so every reading carries an accurate UTC `recordedAt` timestamp
- **Per-device API key** (`X-Device-Id` + `X-Device-Key`) and offline retry buffering
