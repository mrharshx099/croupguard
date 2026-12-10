/*
 * CropGuard ESP32 Firmware (Phase 5) — Soil Moisture ONLY
 *
 * Reads a RESISTIVE soil moisture sensor with an LM393 comparator module
 * using the analog output pin (AO) ONLY (leave the digital DO pin disconnected).
 * Power the LM393 module from the ESP32 3V3 pin (3.3V) so AO stays within
 * the safe 0-3.3V input limit of GPIO 34 (ADC1_CH6), averages multiple samples,
 * converts to 0-100% (clamped), syncs UTC time via NTP, and POSTs JSON to
 * /api/v1/sensors/ingest (HTTP or HTTPS, e.g. Render) every 30 seconds.
 *
 * Note: Air temperature, humidity, and rainfall come from OpenWeatherMap,
 * and soil pH is entered manually by the farmer in the CropGuard app.
 */

#include <WiFi.h>
#include <WiFiClientSecure.h>
#include <HTTPClient.h>
#include <time.h>
#include <math.h>
#include <string.h>

#include "secrets.h"

// Hardware pin (GPIO 34 is ADC1_CH6 — input-only ADC1 pin, safe alongside Wi-Fi)
const int SOIL_MOISTURE_PIN = 34;

// Sampling configuration
// Set CALIBRATION_MODE to true to print raw ADC every 2s with NO HTTP POST.
// Set back to false for normal 30-second live uploads to CropGuard.
const bool CALIBRATION_MODE = false;
const int NUM_SAMPLES = 10;
const unsigned long SAMPLE_DELAY_MS = 15;
const unsigned long CALIBRATION_INTERVAL_MS = 2000;
const unsigned long POST_INTERVAL_MS = 30000; // 30 seconds for testing

// Resistive LM393 AO calibration defaults (12-bit ESP32 ADC: 0..4095).
// On a standard 3.3V resistive LM393 module, water conducts between the two
// probe prongs and lowers the AO voltage: WET reads LOWER raw ADC than DRY.
// Update both constants after measuring your own sensor in dry air and water.
const int MOISTURE_RAW_DRY = 4095; // Measured dry air baseline (0% moisture)
const int MOISTURE_RAW_WET = 1857; // Measured clean tap water baseline (100% moisture)

// Firmware metadata and NTP servers
const char* FIRMWARE_VERSION = "1.0.0";
const char* NTP_SERVER_1 = "pool.ntp.org";
const char* NTP_SERVER_2 = "time.nist.gov";
const int MIN_VALID_YEAR = 2025;

// Small RAM buffer to retry failed uploads when Wi-Fi or backend recovers
struct PendingReading {
  float moisturePct;
  char recordedAt[25];
};

const int MAX_QUEUE_SIZE = 10;
PendingReading retryQueue[MAX_QUEUE_SIZE];
int queueCount = 0;

unsigned long lastSampleMillis = 0;
bool firstRun = true;

void enqueueReading(float moisturePct, const char* recordedAt) {
  if (queueCount < MAX_QUEUE_SIZE) {
    retryQueue[queueCount].moisturePct = moisturePct;
    snprintf(retryQueue[queueCount].recordedAt, sizeof(retryQueue[queueCount].recordedAt), "%s", recordedAt);
    queueCount++;
  } else {
    // Shift left and keep the newest readings
    for (int i = 1; i < MAX_QUEUE_SIZE; i++) {
      retryQueue[i - 1] = retryQueue[i];
    }
    retryQueue[MAX_QUEUE_SIZE - 1].moisturePct = moisturePct;
    snprintf(retryQueue[MAX_QUEUE_SIZE - 1].recordedAt, sizeof(retryQueue[MAX_QUEUE_SIZE - 1].recordedAt), "%s", recordedAt);
  }
}

bool ensureWifiConnected() {
  if (WiFi.status() == WL_CONNECTED) {
    return true;
  }

  Serial.print("[WiFi] Connecting to ");
  Serial.println(WIFI_SSID);
  WiFi.mode(WIFI_STA);
  WiFi.begin(WIFI_SSID, WIFI_PASSWORD);

  int attempts = 0;
  while (WiFi.status() != WL_CONNECTED && attempts < 20) {
    delay(500);
    Serial.print(".");
    attempts++;
  }
  Serial.println();

  if (WiFi.status() == WL_CONNECTED) {
    Serial.print("[WiFi] Connected. IP: ");
    Serial.println(WiFi.localIP());
    return true;
  }

  Serial.println("[WiFi] Connection failed. Will retry next cycle.");
  return false;
}

bool syncAndGetIsoUtc(char* outBuffer, size_t bufferLen) {
  struct tm timeinfo;
  if (!getLocalTime(&timeinfo, 5000)) {
    configTime(0, 0, NTP_SERVER_1, NTP_SERVER_2);
    if (!getLocalTime(&timeinfo, 5000)) {
      return false;
    }
  }

  int year = timeinfo.tm_year + 1900;
  if (year < MIN_VALID_YEAR) {
    return false;
  }

  snprintf(
      outBuffer,
      bufferLen,
      "%04d-%02d-%02dT%02d:%02d:%02dZ",
      year,
      timeinfo.tm_mon + 1,
      timeinfo.tm_mday,
      timeinfo.tm_hour,
      timeinfo.tm_min,
      timeinfo.tm_sec);
  return true;
}

int readAveragedMoistureRaw() {
  long sum = 0;
  for (int i = 0; i < NUM_SAMPLES; i++) {
    sum += analogRead(SOIL_MOISTURE_PIN);
    delay(SAMPLE_DELAY_MS);
  }
  return (int)(sum / NUM_SAMPLES);
}

float rawToMoisturePercent(int rawValue) {
  int span = MOISTURE_RAW_WET - MOISTURE_RAW_DRY;
  if (span == 0) {
    return 0.0f;
  }

  float pct = ((float)(rawValue - MOISTURE_RAW_DRY) * 100.0f) / (float)span;
  if (!isfinite(pct)) {
    return 0.0f;
  }
  if (pct < 0.0f) {
    pct = 0.0f;
  } else if (pct > 100.0f) {
    pct = 100.0f;
  }
  return pct;
}

bool postMoistureReading(float moisturePct, const char* recordedAt) {
  // Never send an out-of-range value
  if (!isfinite(moisturePct) || moisturePct < 0.0f || moisturePct > 100.0f) {
    Serial.println("[POST] Aborted: moisturePct out of 0-100 range.");
    return false;
  }

  if (WiFi.status() != WL_CONNECTED) {
    return false;
  }

  char payload[180];
  snprintf(
      payload,
      sizeof(payload),
      "{\"soilMoisturePct\":%.1f,\"recordedAt\":\"%s\",\"firmwareVersion\":\"%s\"}",
      moisturePct,
      recordedAt,
      FIRMWARE_VERSION);

  HTTPClient http;
  WiFiClientSecure secureClient;
  // 60s connect/handshake/read timeouts allow Render free-tier cold starts (~50s+) cleanly.
  http.setConnectTimeout(60000);
  http.setTimeout(60000);

  bool began = false;
  if (strncmp(BACKEND_INGEST_URL, "https://", 8) == 0) {
    // Demo TLS mode: skips root CA pinning so rotating cloud certs do not break uploads.
    // Replace with Root CA pinning before field production deployment.
    secureClient.setInsecure();
    secureClient.setHandshakeTimeout(60);
    began = http.begin(secureClient, BACKEND_INGEST_URL);
  } else {
    began = http.begin(BACKEND_INGEST_URL);
  }

  if (!began) {
    Serial.println("[POST] Invalid BACKEND_INGEST_URL.");
    return false;
  }

  http.addHeader("Content-Type", "application/json");
  http.addHeader("X-Device-Id", DEVICE_ID);
  http.addHeader("X-Device-Key", DEVICE_API_KEY);

  int httpCode = http.POST((uint8_t*)payload, strlen(payload));
  Serial.print("[POST] HTTP status: ");
  Serial.println(httpCode);

  if (httpCode > 0) {
    String responseBody = http.getString();
    Serial.print("[POST] Response: ");
    Serial.println(responseBody);
  } else {
    Serial.print("[POST] Request error: ");
    Serial.println(http.errorToString(httpCode));
  }

  http.end();
  return (httpCode >= 200 && httpCode < 300);
}

bool flushRetryQueue() {
  while (queueCount > 0 && WiFi.status() == WL_CONNECTED) {
    Serial.print("[RETRY] Sending buffered reading (remaining=");
    Serial.print(queueCount);
    Serial.println(")...");

    if (postMoistureReading(retryQueue[0].moisturePct, retryQueue[0].recordedAt)) {
      for (int i = 1; i < queueCount; i++) {
        retryQueue[i - 1] = retryQueue[i];
      }
      queueCount--;
    } else {
      Serial.println("[RETRY] Backend unreachable; keeping buffered readings.");
      return false;
    }
  }
  return true;
}

void setup() {
  Serial.begin(115200);
  delay(500);
  Serial.println("\n=== CropGuard ESP32 Soil Moisture Node (Resistive LM393 AO) ===");

  analogReadResolution(12);       // 0 - 4095
  analogSetAttenuation(ADC_11db); // Full ~0 - 3.3V ADC range on ESP32

  if (CALIBRATION_MODE) {
    Serial.println("[CALIBRATION] Mode ENABLED: reading GPIO 34 every 2s (NO Wi-Fi/HTTP POST).");
    return;
  }

  if (ensureWifiConnected()) {
    configTime(0, 0, NTP_SERVER_1, NTP_SERVER_2);
    char ts[25];
    if (syncAndGetIsoUtc(ts, sizeof(ts))) {
      Serial.print("[NTP] Time synced (UTC): ");
      Serial.println(ts);
    } else {
      Serial.println("[NTP] Initial sync pending; will retry before upload.");
    }
  }
}

void loop() {
  unsigned long now = millis();
  unsigned long intervalMs = CALIBRATION_MODE ? CALIBRATION_INTERVAL_MS : POST_INTERVAL_MS;
  if (!firstRun && (unsigned long)(now - lastSampleMillis) < intervalMs) {
    delay(200);
    return;
  }
  firstRun = false;
  lastSampleMillis = now;

  // 1. Read & convert resistive LM393 (AO) soil moisture sensor (ADC1 GPIO 34)
  int rawValue = readAveragedMoistureRaw();
  float moisturePct = rawToMoisturePercent(rawValue);

  if (CALIBRATION_MODE) {
    Serial.print("[CALIBRATION] Raw ADC avg=");
    Serial.print(rawValue);
    Serial.print(" | Mapped moisture=");
    Serial.print(moisturePct, 1);
    Serial.println("% (NO POST)");
    return;
  }

  Serial.print("[SENSOR] Raw ADC avg=");
  Serial.print(rawValue);
  Serial.print(" | Moisture=");
  Serial.print(moisturePct, 1);
  Serial.println("%");

  // 2. Check Wi-Fi & NTP sync
  if (!ensureWifiConnected()) {
    return;
  }

  char recordedAt[25];
  if (!syncAndGetIsoUtc(recordedAt, sizeof(recordedAt))) {
    Serial.println("[NTP] Time not synced yet (>=2025 UTC required); skipping POST.");
    return;
  }

  // 3. Flush queued readings first; if backend fails, queue current reading without blocking next read
  bool sent = false;
  if (flushRetryQueue()) {
    sent = postMoistureReading(moisturePct, recordedAt);
  }

  if (!sent) {
    enqueueReading(moisturePct, recordedAt);
    Serial.print("[QUEUE] Saved for retry next cycle. Buffered count=");
    Serial.println(queueCount);
  }
}
