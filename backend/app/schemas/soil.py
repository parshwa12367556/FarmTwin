"""Pydantic schemas for M04 Soil Monitoring.

Readings come only from authenticated devices. Values outside the physical
range are rejected with 422 and never stored (NFR-DATA-02, SEC-326). Raw and
calibrated values are returned separately with the calibration date.
"""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.schemas.common import UtcDatetime

MESSAGE_ID_PATTERN = r"^[A-Za-z0-9_.:-]{8,64}$"
SOIL_SCHEMA_VERSIONS = Literal["1"]
SOIL_SOURCES = Literal["measured", "simulated"]
FreshnessStatus = Literal["fresh", "stale", "no_data", "disabled"]


class _StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)


# ---------------------------------------------------------------------------
# Device telemetry ingest (FR-M04-01)
# ---------------------------------------------------------------------------


class SoilTelemetryRequest(_StrictModel):
    schema_version: SOIL_SCHEMA_VERSIONS
    msg_id: str = Field(pattern=MESSAGE_ID_PATTERN)
    ts: datetime
    source: SOIL_SOURCES
    soil_moisture_percent: float | None = Field(default=None, ge=0, le=100)
    soil_ph: float | None = Field(default=None, ge=0, le=14)

    @model_validator(mode="after")
    def _at_least_one_value(self) -> "SoilTelemetryRequest":
        if self.soil_moisture_percent is None and self.soil_ph is None:
            raise ValueError("At least one of soil_moisture_percent or soil_ph is required")
        return self


class SoilTelemetryResponse(BaseModel):
    accepted: bool = True
    device_id: str
    message_id: str
    schema_version: str
    recorded_at: UtcDatetime
    received_at: UtcDatetime
    source: SOIL_SOURCES
    soil_moisture_raw: float | None
    soil_ph_raw: float | None
    soil_moisture_calibrated: float | None
    soil_ph_calibrated: float | None
    calibration_date: UtcDatetime | None


# ---------------------------------------------------------------------------
# Latest readings and history (FR-M04-02, FR-M04-03, FR-M04-05)
# ---------------------------------------------------------------------------


class SoilLatestItem(BaseModel):
    device_id: str
    device_name: str
    device_type: str
    registration_status: str
    associated_robot_uid: str | None
    soil_moisture_raw: float | None
    soil_ph_raw: float | None
    soil_moisture_calibrated: float | None
    soil_ph_calibrated: float | None
    calibration_configured: bool
    calibration_date: UtcDatetime | None
    recorded_at: UtcDatetime | None
    received_at: UtcDatetime | None
    source: SOIL_SOURCES | None
    schema_version: str | None
    age_seconds: int | None
    stale: bool
    freshness_status: FreshnessStatus
    sensor_available: bool


class SoilLatestResponse(BaseModel):
    generated_at: UtcDatetime
    stale_timeout_seconds: int
    items: list[SoilLatestItem]
    total: int
    limit: int
    offset: int


class SoilReadingItem(BaseModel):
    message_id: str
    device_id: str
    schema_version: str
    recorded_at: UtcDatetime
    received_at: UtcDatetime
    source: SOIL_SOURCES
    soil_moisture_raw: float | None
    soil_ph_raw: float | None
    soil_moisture_calibrated: float | None
    soil_ph_calibrated: float | None
    calibration_date: UtcDatetime | None


class SoilHistoryResponse(BaseModel):
    generated_at: UtcDatetime
    device_id: str
    items: list[SoilReadingItem]
    total: int
    limit: int
    offset: int


# ---------------------------------------------------------------------------
# Calibration (FR-M04-03)
# ---------------------------------------------------------------------------


class SoilCalibrationRequest(_StrictModel):
    moisture_slope: float = Field(ge=0.01, le=1000)
    moisture_offset: float = Field(ge=-1000, le=1000)
    ph_slope: float = Field(ge=0.01, le=1000)
    ph_offset: float = Field(ge=-1000, le=1000)
    calibrated_at: datetime
    current_password: str = Field(min_length=1, max_length=1024)


class SoilCalibrationResponse(BaseModel):
    device_id: str
    configured: bool
    moisture_slope: float | None
    moisture_offset: float | None
    ph_slope: float | None
    ph_offset: float | None
    calibrated_at: UtcDatetime | None
    created_at: UtcDatetime | None


# ---------------------------------------------------------------------------
# Thresholds (FR-M04-04)
# ---------------------------------------------------------------------------


def _check_bounds(
    moisture_min: float | None,
    moisture_max: float | None,
    ph_min: float | None,
    ph_max: float | None,
) -> None:
    if (
        moisture_min is not None
        and moisture_max is not None
        and moisture_min > moisture_max
    ):
        raise ValueError("moisture_min_percent must not be greater than moisture_max_percent")
    if ph_min is not None and ph_max is not None and ph_min > ph_max:
        raise ValueError("ph_min must not be greater than ph_max")


class SoilThresholdUpdateRequest(_StrictModel):
    moisture_min_percent: float | None = Field(default=None, ge=0, le=100)
    moisture_max_percent: float | None = Field(default=None, ge=0, le=100)
    ph_min: float | None = Field(default=None, ge=0, le=14)
    ph_max: float | None = Field(default=None, ge=0, le=14)
    current_password: str = Field(min_length=1, max_length=1024)

    @model_validator(mode="after")
    def _bounds(self) -> "SoilThresholdUpdateRequest":
        _check_bounds(
            self.moisture_min_percent,
            self.moisture_max_percent,
            self.ph_min,
            self.ph_max,
        )
        return self


class DeviceSoilThresholdResponse(BaseModel):
    device_id: str
    configured: bool
    moisture_min_percent: float | None
    moisture_max_percent: float | None
    ph_min: float | None
    ph_max: float | None
    updated_at: UtcDatetime | None


class CropSoilProfileResponse(BaseModel):
    crop_code: str
    crop_name: str
    configured: bool
    moisture_min_percent: float | None
    moisture_max_percent: float | None
    ph_min: float | None
    ph_max: float | None
    updated_at: UtcDatetime


class CropSoilProfileListResponse(BaseModel):
    items: list[CropSoilProfileResponse]
    total: int
