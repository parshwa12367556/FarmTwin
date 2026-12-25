"""Pydantic schemas for M05 Environmental Monitoring.

Supported measurements: air temperature (degrees C), relative humidity (%),
and rain status ("dry"/"rain"). Units are fixed by the field name; unknown
fields (including unknown measurement types or units) are rejected. No
rainfall millimetre measurement is accepted because the approved sensor is a
rain state detector (FR-M05-01, FR-M05-04).
"""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.schemas.common import UtcDatetime

MESSAGE_ID_PATTERN = r"^[A-Za-z0-9_.:-]{8,64}$"
ENVIRONMENT_SCHEMA_VERSIONS = Literal["1"]
ENVIRONMENT_SOURCES = Literal["measured", "simulated"]
RainStatus = Literal["dry", "rain"]
FreshnessStatus = Literal["fresh", "stale", "no_data", "disabled"]


class _StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)


# ---------------------------------------------------------------------------
# Device telemetry ingest (FR-M05-01, FR-M05-04)
# ---------------------------------------------------------------------------


class EnvironmentTelemetryRequest(_StrictModel):
    schema_version: ENVIRONMENT_SCHEMA_VERSIONS
    msg_id: str = Field(pattern=MESSAGE_ID_PATTERN)
    ts: datetime
    source: ENVIRONMENT_SOURCES
    temperature_c: float | None = None
    humidity_percent: float | None = None
    rain_status: RainStatus | None = None

    @model_validator(mode="after")
    def _at_least_one_value(self) -> "EnvironmentTelemetryRequest":
        if (
            self.temperature_c is None
            and self.humidity_percent is None
            and self.rain_status is None
        ):
            raise ValueError(
                "At least one of temperature_c, humidity_percent or "
                "rain_status is required"
            )
        return self


class EnvironmentTelemetryResponse(BaseModel):
    accepted: bool = True
    device_id: str
    message_id: str
    schema_version: str
    recorded_at: UtcDatetime
    received_at: UtcDatetime
    source: ENVIRONMENT_SOURCES
    temperature_c: float | None
    humidity_percent: float | None
    rain_status: RainStatus | None


# ---------------------------------------------------------------------------
# Latest readings and history (FR-M05-02)
# ---------------------------------------------------------------------------


class EnvironmentLatestItem(BaseModel):
    device_id: str
    device_name: str
    device_type: str
    registration_status: str
    associated_robot_uid: str | None
    temperature_c: float | None
    humidity_percent: float | None
    rain_status: RainStatus | None
    recorded_at: UtcDatetime | None
    received_at: UtcDatetime | None
    source: ENVIRONMENT_SOURCES | None
    schema_version: str | None
    age_seconds: int | None
    stale: bool
    freshness_status: FreshnessStatus
    sensor_available: bool


class EnvironmentLatestResponse(BaseModel):
    generated_at: UtcDatetime
    stale_timeout_seconds: int
    items: list[EnvironmentLatestItem]
    total: int
    limit: int
    offset: int


class EnvironmentReadingItem(BaseModel):
    message_id: str
    device_id: str
    schema_version: str
    recorded_at: UtcDatetime
    received_at: UtcDatetime
    source: ENVIRONMENT_SOURCES
    temperature_c: float | None
    humidity_percent: float | None
    rain_status: RainStatus | None


class EnvironmentHistoryResponse(BaseModel):
    generated_at: UtcDatetime
    device_id: str
    items: list[EnvironmentReadingItem]
    total: int
    limit: int
    offset: int


# ---------------------------------------------------------------------------
# Thresholds (configuration only; alert processing is M13)
# ---------------------------------------------------------------------------


def _check_bounds(
    temperature_min: float | None,
    temperature_max: float | None,
    humidity_min: float | None,
    humidity_max: float | None,
) -> None:
    if (
        temperature_min is not None
        and temperature_max is not None
        and temperature_min > temperature_max
    ):
        raise ValueError(
            "temperature_min_c must not be greater than temperature_max_c"
        )
    if (
        humidity_min is not None
        and humidity_max is not None
        and humidity_min > humidity_max
    ):
        raise ValueError(
            "humidity_min_percent must not be greater than humidity_max_percent"
        )


class EnvironmentThresholdUpdateRequest(_StrictModel):
    temperature_min_c: float | None = Field(default=None, ge=-40, le=80)
    temperature_max_c: float | None = Field(default=None, ge=-40, le=80)
    humidity_min_percent: float | None = Field(default=None, ge=0, le=100)
    humidity_max_percent: float | None = Field(default=None, ge=0, le=100)
    current_password: str = Field(min_length=1, max_length=1024)

    @model_validator(mode="after")
    def _bounds(self) -> "EnvironmentThresholdUpdateRequest":
        _check_bounds(
            self.temperature_min_c,
            self.temperature_max_c,
            self.humidity_min_percent,
            self.humidity_max_percent,
        )
        return self


class DeviceEnvironmentThresholdResponse(BaseModel):
    device_id: str
    configured: bool
    temperature_min_c: float | None
    temperature_max_c: float | None
    humidity_min_percent: float | None
    humidity_max_percent: float | None
    updated_at: UtcDatetime | None
