"""Pydantic schemas defining the CropGuard v1 API contract."""

from datetime import date, datetime, timezone
from typing import Literal, Optional

from pydantic import BaseModel, Field, field_validator


CropType = Literal["cotton", "onion", "turmeric", "groundnut"]
LanguageCode = Literal["en", "mr", "hi"]
PestLevel = Literal["none", "low", "high"]
RiskLevel = Literal["low", "medium", "high", "insufficient_data"]

# Minimum valid NTP timestamp (prevents accepting unsynced 1970/2000 ESP32 clocks)
MIN_VALID_NTP_TIMESTAMP = datetime(2025, 1, 1, tzinfo=timezone.utc)


class HealthResponse(BaseModel):
    status: str
    service: str
    version: str
    environment: str
    firebase_configured: bool = Field(alias="firebaseConfigured")
    openweather_configured: bool = Field(alias="openweatherConfigured")
    emulator_mode: bool = Field(alias="emulatorMode")
    model_loaded: bool = Field(alias="modelLoaded")

    model_config = {"populate_by_name": True}


class UserSyncRequest(BaseModel):
    language: LanguageCode = "en"
    fcm_token: Optional[str] = Field(default=None, alias="fcmToken")

    model_config = {"populate_by_name": True}


class UserProfileResponse(BaseModel):
    uid: str
    email: Optional[str] = None
    display_name: Optional[str] = Field(default=None, alias="displayName")
    role: Literal["farmer", "admin"] = "farmer"
    language: LanguageCode = "en"

    model_config = {"populate_by_name": True}


class SoilNpk(BaseModel):
    n: Optional[float] = Field(default=None, ge=0, le=2000)
    p: Optional[float] = Field(default=None, ge=0, le=2000)
    k: Optional[float] = Field(default=None, ge=0, le=5000)


class FarmCreateRequest(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    crop: CropType
    sowing_date: date = Field(alias="sowingDate")
    district: str = Field(min_length=2, max_length=60)
    latitude: float = Field(ge=-90.0, le=90.0)
    longitude: float = Field(ge=-180.0, le=180.0)
    soil_npk: Optional[SoilNpk] = Field(default=None, alias="soilNpk")

    model_config = {"populate_by_name": True}


class FarmUpdateRequest(BaseModel):
    name: Optional[str] = Field(default=None, min_length=1, max_length=100)
    crop: Optional[CropType] = None
    sowing_date: Optional[date] = Field(default=None, alias="sowingDate")
    district: Optional[str] = Field(default=None, min_length=2, max_length=60)
    latitude: Optional[float] = Field(default=None, ge=-90.0, le=90.0)
    longitude: Optional[float] = Field(default=None, ge=-180.0, le=180.0)
    soil_npk: Optional[SoilNpk] = Field(default=None, alias="soilNpk")
    active: Optional[bool] = None

    model_config = {"populate_by_name": True}


class PairDeviceRequest(BaseModel):
    device_id: str = Field(min_length=3, max_length=64, alias="deviceId")
    device_key: str = Field(min_length=8, max_length=128, alias="deviceKey")

    model_config = {"populate_by_name": True}


class SoilOnlyReadingBase(BaseModel):
    """Soil-only reading payload (soil moisture and soil pH; either may be sent alone)."""

    soil_moisture_pct: Optional[float] = Field(
        default=None, ge=0.0, le=100.0, alias="soilMoisturePct"
    )
    soil_ph: Optional[float] = Field(default=None, ge=0.0, le=14.0, alias="soilPh")

    model_config = {"populate_by_name": True, "extra": "forbid"}


class ManualReadingRequest(SoilOnlyReadingBase):
    """Manual soil moisture and/or pH entered by the farmer."""


class SimulatedReadingRequest(SoilOnlyReadingBase):
    """Simulated soil moisture (and optional pH) sent via the same soil ingest interface."""


class DeviceCreateRequest(BaseModel):
    device_id: str = Field(
        min_length=3, max_length=64, pattern=r"^[a-zA-Z0-9_-]+$", alias="deviceId"
    )

    model_config = {"populate_by_name": True}


class SensorIngestRequest(BaseModel):
    """Payload sent by ESP32 over Wi-Fi with NTP-synced timestamp (soil moisture only)."""

    soil_moisture_pct: float = Field(ge=0.0, le=100.0, alias="soilMoisturePct")
    recorded_at: datetime = Field(alias="recordedAt")
    firmware_version: str = Field(default="1.0.0", alias="firmwareVersion")

    model_config = {"populate_by_name": True, "extra": "forbid"}

    @field_validator("recorded_at")
    @classmethod
    def validate_ntp_timestamp(cls, value: datetime) -> datetime:
        """Ensure ESP32 supplied a timezone-aware NTP-synced timestamp."""
        if value.tzinfo is None:
            raise ValueError("recordedAt must include timezone info (UTC ISO-8601).")
        if value.astimezone(timezone.utc) < MIN_VALID_NTP_TIMESTAMP:
            raise ValueError("recordedAt appears unsynced (before 2025-01-01).")
        return value.astimezone(timezone.utc)


class AssessRiskRequest(BaseModel):
    insect_reports: dict[str, PestLevel] = Field(
        default_factory=dict, alias="insectReports"
    )
    leaf_image_id: Optional[str] = Field(default=None, alias="leafImageId")


class LeafAnalysisResponse(BaseModel):
    image_id: str = Field(alias="imageId")
    accepted: bool
    status: Optional[str] = None
    predicted_label: Optional[str] = Field(default=None, alias="predictedLabel")
    predicted_crop: Optional[str] = Field(default=None, alias="predictedCrop")
    confidence: float = Field(ge=0.0, le=1.0)
    model_version: str = Field(alias="modelVersion")
    reason: Optional[str] = None
    note: Optional[str] = None
    not_supported_diseases: list[str] = Field(
        default_factory=list, alias="notSupportedDiseases"
    )

    model_config = {"populate_by_name": True}
