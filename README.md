# CropGuard

**Multi-Parameter Predictive Disease Detection System for Crops Using AI, Weather, Soil and Insect Data**

Built for farmers in Maharashtra, India (Cotton, Onion, Turmeric, Groundnut).

## Repository Layout
- `app/` — Farmer Flutter app (Android first, Google Sign-In)
- `admin/` — Admin Flutter Web dashboard
- `backend/` — Python 3.12 FastAPI backend, Risk Fusion Engine, OpenWeatherMap integration, and backend leaf image storage (`ImageStorageInterface`)
- `ml/` — Leaf disease dataset audit, CNN training, and evaluation scripts
- `firmware/` — ESP32 Arduino firmware (NTP sync, capacitive soil moisture only; soil pH is entered manually)
- `firebase/` — Firestore security rules, composite indexes, and emulator config (Spark free tier)
- `docs/` — [Database Schema](docs/DATABASE_SCHEMA.md) and [API Contract](docs/API_CONTRACT.md)

## Quick Backend Setup (Python 3.12)
```bash
cd backend
source .venv/bin/activate
pytest
```
