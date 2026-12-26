"""Pydantic response schemas for the M03 Main Dashboard.

The dashboard is read-only. Every response states the freshness of its data.
Sources owned by modules that are not implemented yet return an explicit
``not_integrated`` status and null or empty values. No default readings are
invented.
"""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel

from app.schemas.common import UtcDatetime

IntegrationStatus = Literal["available", "not_integrated"]
AccessScope = Literal["all", "assigned_robots"]
CommunicationHealth = Literal["online", "stale", "no_heartbeat", "disabled"]
ReadingSource = Literal["measured", "simulated"]

SOIL_MODULES = ("M04",)
ENVIRONMENT_MODULES = ("M05",)
IRRIGATION_MODULES = ("M08",)
WATER_MODULES = ("M09",)
POWER_MODULES = ("M10",)
LOCATION_MODULES = ("M07",)
ALERT_MODULES = ("M13", "M17")


class ModuleAvailability(BaseModel):
    """State of one dashboard data source."""

    module: str
    name: str
    status: IntegrationStatus
    reason: str | None = None
    last_updated: datetime | None = None


class DashboardScope(BaseModel):
    """Data scope applied to the current request."""

    user_id: int
    username: str
    role: str
    access_scope: AccessScope


class SummaryCounts(BaseModel):
    """Dashboard counters.

    ``None`` means the value is not available yet (module not integrated).
    Zero means the source exists and the count is zero.
    """

    farms_total: int | None
    robots_total: int
    robots_active: int
    robots_inactive: int
    robots_online: int
    robots_offline: int
    devices_total: int
    devices_active: int
    devices_inactive: int
    devices_online: int
    devices_offline: int
    monitored_area_hectares: float | None
    active_alerts: int | None


class DashboardSummaryResponse(BaseModel):
    generated_at: datetime
    scope: DashboardScope
    counts: SummaryCounts
    data_sources: list[ModuleAvailability]


class FarmerProfileSummary(BaseModel):
    user_id: int
    username: str
    full_name: str | None
    email: str | None
    role: str
    account_status: str
    last_login_at: datetime | None
    registered_at: datetime


class FarmSummary(BaseModel):
    """Farm contract for the future farm registry integration.

    No farm records exist in M01/M02, so this list is empty until a farm
    registry is implemented and integrated.
    """

    farm_id: str
    name: str
    utara_number: str | None
    latitude: float | None
    longitude: float | None
    boundary_available: bool
    area_hectares: float | None
    registration_status: str


class FarmOverviewResponse(BaseModel):
    generated_at: datetime
    farmer: FarmerProfileSummary
    farm_registry: ModuleAvailability
    farms: list[FarmSummary]
    total: int | None
    access_scope: AccessScope


class AssociatedDeviceSummary(BaseModel):
    device_id: str
    name: str
    online: bool
    last_seen_at: datetime | None
    firmware_version: str | None


class RobotOverviewItem(BaseModel):
    robot_uid: str
    name: str
    model: str | None
    registration_status: str
    operational_status: str
    online: bool
    connectivity_status: Literal["online", "offline"]
    associated_devices: list[AssociatedDeviceSummary]
    last_communication_at: datetime | None
    assigned_farm: str | None
    farm_assignment_status: IntegrationStatus
    updated_at: datetime


class RobotOverviewResponse(BaseModel):
    generated_at: datetime
    farm_registry: ModuleAvailability
    heartbeat_timeout_seconds: int
    items: list[RobotOverviewItem]
    total: int
    limit: int
    offset: int


class AssociatedRobotSummary(BaseModel):
    robot_uid: str
    name: str


class DeviceOverviewItem(BaseModel):
    device_id: str
    name: str
    device_type: str
    registration_status: str
    associated_robot: AssociatedRobotSummary | None
    online: bool
    connectivity_status: Literal["online", "offline"]
    communication_health: CommunicationHealth
    last_heartbeat_at: datetime | None
    firmware_version: str | None


class DeviceOverviewResponse(BaseModel):
    generated_at: datetime
    heartbeat_timeout_seconds: int
    items: list[DeviceOverviewItem]
    total: int
    limit: int
    offset: int


SoilFreshness = Literal["fresh", "stale", "no_data", "disabled"]


class SoilLatestReading(BaseModel):
    """Latest M04 soil reading for one accessible device.

    ``soil_moisture_percent`` and ``soil_ph`` show the calibrated value when a
    calibration exists, otherwise the raw value. Raw and calibrated values are
    also given separately. Devices without data are included with null values.
    """

    device_id: str
    soil_moisture_percent: float | None
    soil_ph: float | None
    soil_moisture_raw: float | None = None
    soil_ph_raw: float | None = None
    soil_moisture_calibrated: float | None = None
    soil_ph_calibrated: float | None = None
    calibration_date: UtcDatetime | None = None
    recorded_at: UtcDatetime | None
    source: ReadingSource | None
    sensor_available: bool | None
    stale: bool = False
    freshness_status: SoilFreshness = "no_data"


class SoilOverviewResponse(BaseModel):
    generated_at: datetime
    integration: ModuleAvailability
    latest_readings: list[SoilLatestReading]
    total: int | None


EnvironmentFreshness = Literal["fresh", "stale", "no_data", "disabled"]


class EnvironmentLatestReading(BaseModel):
    """Latest M05 environmental reading for one accessible device.

    ``rainfall_mm`` is reserved for a future approved rainfall gauge; the
    current rain sensor reports state only, so the field stays null.
    """

    device_id: str
    temperature_c: float | None
    humidity_percent: float | None
    rainfall_mm: float | None = None
    rain_status: str | None
    recorded_at: UtcDatetime | None
    source: ReadingSource | None
    sensor_available: bool | None
    stale: bool = False
    freshness_status: EnvironmentFreshness = "no_data"


class EnvironmentOverviewResponse(BaseModel):
    generated_at: datetime
    integration: ModuleAvailability
    latest_readings: list[EnvironmentLatestReading]
    total: int | None


class IrrigationActivityItem(BaseModel):
    activity_id: str
    action: str
    status: str
    device_id: str | None
    recorded_at: datetime


class IrrigationOverviewResponse(BaseModel):
    generated_at: datetime
    integration: ModuleAvailability
    irrigation_system_status: str | None
    pump_status: str | None
    recent_activities: list[IrrigationActivityItem]
    latest_activity_at: datetime | None


class WaterOverviewResponse(BaseModel):
    generated_at: datetime
    integration: ModuleAvailability
    tank_level_percent: float | None
    water_available_liters: float | None
    flow_rate_liters_per_minute: float | None
    consumption_summary: dict | None
    last_updated: datetime | None


class PowerOverviewResponse(BaseModel):
    generated_at: datetime
    integration: ModuleAvailability
    battery_percentage: float | None
    battery_voltage: float | None
    solar_charging_status: str | None
    power_system_health: str | None
    last_updated: datetime | None


class RobotLocationItem(BaseModel):
    robot_uid: str
    latitude: float | None
    longitude: float | None
    accuracy_meters: float | None
    last_update_at: datetime | None
    location_available: bool
    online: bool | None = None
    location_status: str | None = None
    freshness: str | None = None


class LocationOverviewResponse(BaseModel):
    generated_at: datetime
    integration: ModuleAvailability
    farm_latitude: float | None = None
    farm_longitude: float | None = None
    farm_boundary_available: bool | None = None
    farm_boundary_id: int | None = None
    farm_area_sqm: float | None = None
    farm_area_acres: float | None = None
    zone_count: int = 0
    sensor_count: int = 0
    robot_locations: list[RobotLocationItem] = []
    latest_robot_location: RobotLocationItem | None = None
    last_location_update: datetime | None = None
    location_available: bool = False
    freshness: str | None = None


class AlertItem(BaseModel):
    alert_id: str
    severity: str
    category: str
    status: str
    message: str
    robot_uid: str | None
    device_id: str | None
    created_at: datetime


class AlertsOverviewResponse(BaseModel):
    generated_at: datetime
    integrations: list[ModuleAvailability]
    items: list[AlertItem]
    total: int | None
    active_alerts: int | None
    critical_warnings: int | None
    limit: int
    offset: int


class ActivityItem(BaseModel):
    id: int
    event_type: str
    category: Literal["account", "role", "robot", "device", "association", "credential"]
    summary: str
    actor_user_id: int | None
    actor_username: str | None
    target_user_id: int | None
    robot_uid: str | None
    device_id: str | None
    occurred_at: datetime


class RecentActivitiesResponse(BaseModel):
    generated_at: datetime
    items: list[ActivityItem]
    total: int
    limit: int
    offset: int
