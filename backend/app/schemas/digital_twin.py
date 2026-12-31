"""Pydantic schemas for M11 Real-Time Digital Twin."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel

from app.schemas.common import UtcDatetime
from app.schemas.location import CoordinatePoint

IntegrationStatus = Literal["available", "not_integrated", "unavailable"]
ConnectionState = Literal[
    "online",
    "offline",
    "connecting",
    "stale",
    "unknown",
    "fault",
]
DataFreshness = Literal["fresh", "stale", "no_data", "disabled", "invalid"]
EquipmentState = Literal["available", "not_integrated", "unavailable"]


class ModuleStatusItem(BaseModel):
    module: str
    name: str
    status: IntegrationStatus
    last_updated: UtcDatetime | None = None
    reason: str | None = None


class RealtimeTransportInfo(BaseModel):
    mode: str
    protocol: str
    mqtt_integrated: bool
    production_realtime: bool
    status_label: str
    note: str


class FarmSummaryItem(BaseModel):
    farm_id: int
    owner_user_id: int
    farm_name: str
    utara_number: str | None = None
    area_sqm: float | None = None
    area_acres: float | None = None
    status: str
    revision: int
    zone_count: int
    robot_count: int
    sensor_count: int
    centroid: CoordinatePoint | None = None
    updated_at: UtcDatetime


class FarmTwinListResponse(BaseModel):
    generated_at: UtcDatetime
    items: list[FarmSummaryItem]
    total: int


class TwinZoneItem(BaseModel):
    zone_id: int
    name: str
    zone_type: str | None = None
    crop: str | None = None
    status: str
    area_sqm: float | None = None
    area_acres: float | None = None
    boundary: list[CoordinatePoint]
    sensor_ids: list[str] = []


class TwinBoundaryInfo(BaseModel):
    farm_id: int
    farm_name: str
    utara_number: str | None = None
    boundary: list[CoordinatePoint]
    area_sqm: float | None = None
    area_acres: float | None = None
    status: str
    revision: int
    verified_at: UtcDatetime | None = None
    created_at: UtcDatetime
    updated_at: UtcDatetime
    centroid: CoordinatePoint | None = None


class TwinGpsPosition(BaseModel):
    latitude: float | None = None
    longitude: float | None = None
    accuracy_meters: float | None = None
    altitude_meters: float | None = None
    speed_mps: float | None = None
    heading_degrees: float | None = None
    fix_quality: str | None = None
    device_timestamp: UtcDatetime | None = None
    received_at: UtcDatetime | None = None
    age_seconds: int | None = None
    freshness: DataFreshness = "no_data"
    location_available: bool = False
    source_module: str = "M07"


class TwinRobotComponent(BaseModel):
    component_id: str
    name: str
    category: str
    status: str
    source_module: str
    details: str | None = None


class TwinRobotSubsystems(BaseModel):
    # M08
    pump_status: str | None = None
    irrigation_status: str | None = None
    irrigation_source_status: IntegrationStatus = "not_integrated"
    # M09
    tank_level_percent: float | None = None
    flow_rate_lpm: float | None = None
    water_source_status: IntegrationStatus = "not_integrated"
    # M10
    battery_percent: float | None = None
    battery_voltage: float | None = None
    solar_charging_status: str | None = None
    power_source_status: IntegrationStatus = "not_integrated"
    # M17
    active_fault: str | None = None
    fault_source_status: IntegrationStatus = "not_integrated"


class TwinRobotState(BaseModel):
    robot_uid: str
    name: str
    model: str | None = None
    registration_status: str
    operational_status: str
    device_id: str | None = None
    connection_status: ConnectionState
    online: bool
    last_communication_at: UtcDatetime | None = None
    movement_state: str = "unknown"
    direction: str | None = None
    speed_percent: int | None = None
    speed_mps: float | None = None
    emergency_stop_active: bool = False
    obstacle_stop_active: bool = False
    control_source_module: str = "M06"
    control_workflow_note: str = (
        "Read-only view. Robot movement commands must use authorized M06 control endpoints."
    )
    gps: TwinGpsPosition
    subsystems: TwinRobotSubsystems
    sensor_availability: dict[str, str]
    components: list[TwinRobotComponent] = []


class TwinReadingField(BaseModel):
    metric: str
    label: str
    value: float | str | None = None
    unit: str | None = None
    source: str | None = None
    source_module: str
    recorded_at: UtcDatetime | None = None
    freshness: DataFreshness = "no_data"


class TwinSensorItem(BaseModel):
    device_id: str
    device_name: str
    device_type: str
    registration_status: str
    associated_robot_uid: str | None = None
    farm_zone_id: int | None = None
    farm_zone_name: str | None = None
    connection_status: ConnectionState
    online: bool
    last_seen_at: UtcDatetime | None = None
    position_available: bool = False
    latitude: float | None = None
    longitude: float | None = None
    accuracy_meters: float | None = None
    position_status: str | None = None
    sensor_types: list[str] = []
    readings: list[TwinReadingField] = []
    freshness: DataFreshness = "no_data"
    last_reading_at: UtcDatetime | None = None


class TwinEquipmentItem(BaseModel):
    equipment_id: str
    name: str
    category: str
    status: EquipmentState
    source_module: str
    details: str
    last_updated: UtcDatetime | None = None


class FarmTwinMetadataResponse(BaseModel):
    generated_at: UtcDatetime
    farm: TwinBoundaryInfo
    zones: list[TwinZoneItem]
    robots_count: int
    sensors_count: int
    positioned_sensors_count: int
    modules: list[ModuleStatusItem]
    transport: RealtimeTransportInfo
    equipment: list[TwinEquipmentItem]


class FarmTwinStateResponse(BaseModel):
    generated_at: UtcDatetime
    event_cursor: int
    farm: TwinBoundaryInfo
    zones: list[TwinZoneItem]
    robots: list[TwinRobotState]
    sensors: list[TwinSensorItem]
    equipment: list[TwinEquipmentItem]
    modules: list[ModuleStatusItem]
    transport: RealtimeTransportInfo


class FarmTwinSensorsResponse(BaseModel):
    generated_at: UtcDatetime
    farm_id: int
    items: list[TwinSensorItem]
    total: int
    limit: int
    offset: int


class TwinHistoryPoint(BaseModel):
    location_id: int
    robot_uid: str
    device_id: str
    latitude: float
    longitude: float
    accuracy_meters: float | None = None
    speed_mps: float | None = None
    heading_degrees: float | None = None
    fix_quality: str | None = None
    device_timestamp: UtcDatetime
    received_at: UtcDatetime


class FarmTwinHistoryResponse(BaseModel):
    generated_at: UtcDatetime
    farm_id: int
    robot_uid: str | None = None
    items: list[TwinHistoryPoint]
    total: int
    limit: int
    offset: int
