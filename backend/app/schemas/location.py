"""Pydantic schemas for M07 GPS tracking and farm mapping."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.schemas.common import UtcDatetime

MESSAGE_ID_PATTERN = r"^[A-Za-z0-9_.:-]{8,64}$"
GPS_SCHEMA_VERSIONS = Literal["1"]
FixQuality = Literal["none", "2d", "3d", "dgps", "rtk", "unknown"]
BoundaryStatus = Literal["draft", "verified"]
ZoneStatus = Literal["active", "inactive"]
SensorStatus = Literal["draft", "verified"]


class _StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)


class CoordinatePoint(_StrictModel):
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)


class FarmBoundaryCreateRequest(_StrictModel):
    farm_name: str = Field(min_length=1, max_length=120)
    utara_number: str | None = Field(default=None, max_length=64)
    boundary: list[CoordinatePoint] = Field(min_length=4, max_length=2000)
    change_reason: str | None = Field(default=None, max_length=200)


class FarmBoundaryUpdateRequest(_StrictModel):
    farm_name: str | None = Field(default=None, min_length=1, max_length=120)
    utara_number: str | None = Field(default=None, max_length=64)
    boundary: list[CoordinatePoint] | None = Field(
        default=None, min_length=4, max_length=2000
    )
    change_reason: str | None = Field(default=None, max_length=200)


class FarmBoundaryVerifyRequest(_StrictModel):
    current_password: str = Field(min_length=1, max_length=1024)


class FarmZoneCreateRequest(_StrictModel):
    name: str = Field(min_length=1, max_length=80)
    zone_type: str | None = Field(default=None, max_length=40)
    crop: str | None = Field(default=None, max_length=80)
    boundary: list[CoordinatePoint] = Field(min_length=4, max_length=2000)


class FarmZoneUpdateRequest(_StrictModel):
    name: str | None = Field(default=None, min_length=1, max_length=80)
    zone_type: str | None = Field(default=None, max_length=40)
    crop: str | None = Field(default=None, max_length=80)
    status: ZoneStatus | None = None
    boundary: list[CoordinatePoint] | None = Field(
        default=None, min_length=4, max_length=2000
    )


class RobotLocationIngestRequest(_StrictModel):
    schema_version: GPS_SCHEMA_VERSIONS
    msg_id: str = Field(pattern=MESSAGE_ID_PATTERN)
    ts: UtcDatetime
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)
    accuracy_meters: float | None = Field(default=None, ge=0, le=10000)
    altitude_meters: float | None = Field(default=None, ge=-500, le=9000)
    speed_mps: float | None = Field(default=None, ge=0, le=100)
    heading_degrees: float | None = Field(default=None, ge=0, le=360)
    fix_quality: FixQuality = "unknown"


class SensorPositionUpsertRequest(_StrictModel):
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)
    accuracy_meters: float | None = Field(default=None, ge=0, le=10000)
    farm_zone_id: int | None = None
    verify: bool = False
    current_password: str | None = Field(default=None, max_length=1024)


# Responses
class FarmBoundaryResponse(BaseModel):
    farm_boundary_id: int
    user_id: int
    farm_name: str
    utara_number: str | None
    boundary: list[CoordinatePoint]
    area_sqm: float | None
    area_acres: float | None
    status: BoundaryStatus
    revision: int
    verified_at: UtcDatetime | None
    created_at: UtcDatetime
    updated_at: UtcDatetime


class FarmBoundaryRevisionResponse(BaseModel):
    revision: int
    status: BoundaryStatus
    area_sqm: float | None
    area_acres: float | None
    boundary: list[CoordinatePoint]
    created_at: UtcDatetime


class FarmZoneResponse(BaseModel):
    zone_id: int
    farm_boundary_id: int
    name: str
    zone_type: str | None
    crop: str | None
    boundary: list[CoordinatePoint]
    area_sqm: float | None
    area_acres: float | None
    status: ZoneStatus
    created_at: UtcDatetime
    updated_at: UtcDatetime


class RobotLocationResponse(BaseModel):
    location_id: int
    robot_uid: str
    device_id: str
    latitude: float
    longitude: float
    accuracy_meters: float | None
    altitude_meters: float | None
    speed_mps: float | None
    heading_degrees: float | None
    fix_quality: str
    device_timestamp: UtcDatetime
    received_at: UtcDatetime
    freshness: str
    age_seconds: int | None
    robot_online: bool | None = None
    location_status: str | None = None


class SensorPositionResponse(BaseModel):
    device_id: str
    farm_boundary_id: int | None
    farm_zone_id: int | None
    latitude: float
    longitude: float
    accuracy_meters: float | None
    status: SensorStatus
    verified_at: UtcDatetime | None
    created_at: UtcDatetime
    updated_at: UtcDatetime


class RobotMapState(BaseModel):
    robot_uid: str
    name: str
    online: bool | None = None
    location_status: str
    latest_location: RobotLocationResponse | None = None


class FarmMapResponse(BaseModel):
    generated_at: UtcDatetime
    farm_boundary: FarmBoundaryResponse | None
    zones: list[FarmZoneResponse]
    sensor_positions: list[SensorPositionResponse]
    latest_robot_location: RobotLocationResponse | None
    robot_locations_count: int
    robots: list[RobotMapState] = []