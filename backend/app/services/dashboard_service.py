"""M03 Main Dashboard service: read-only aggregation over M01 and M02.

M03 owns no tables and no domain state. It reads users, roles, robots,
devices, associations, heartbeat timestamps and the append-only audit log.
Sources that belong to modules not implemented yet return an explicit
``not_integrated`` status and never fabricated values.
"""

from __future__ import annotations

import json
import re
from datetime import datetime

from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.exceptions import validation_error
from app.database.base import ensure_utc, utcnow
from app.models.audit import AuthAuditEvent
from app.models.device import DEVICE_TYPES, Device
from app.models.robot import (
    ROBOT_OPERATIONAL_STATUSES,
    ROBOT_STATUSES,
)
from app.models.user import User
from app.permissions.dependencies import AuthContext
from app.repositories import (
    audit_repo,
    dashboard_repo,
    environment_repo,
    movement_repo,
    robot_repo,
    soil_repo,
)
from app.schemas.dashboard import (
    ActivityItem,
    AlertsOverviewResponse,
    AssociatedDeviceSummary,
    AssociatedRobotSummary,
    DashboardScope,
    DashboardSummaryResponse,
    DeviceOverviewItem,
    DeviceOverviewResponse,
    EnvironmentLatestReading,
    EnvironmentOverviewResponse,
    FarmOverviewResponse,
    FarmerProfileSummary,
    IrrigationOverviewResponse,
    LocationOverviewResponse,
    RobotLocationItem,
    ModuleAvailability,
    PowerOverviewResponse,
    RecentActivitiesResponse,
    RobotOverviewItem,
    RobotOverviewResponse,
    SoilLatestReading,
    SoilOverviewResponse,
    SummaryCounts,
    WaterOverviewResponse,
)
from app.services import environment_service, robot_service, soil_service

# ---------------------------------------------------------------------------
# Module availability descriptors
# ---------------------------------------------------------------------------

FARM_REGISTRY = ModuleAvailability(
    module="farm_registry",
    name="Farm and farmer registry",
    status="not_integrated",
    reason="No farm or farmer registry exists in the implemented M01/M02 baseline.",
)

IRRIGATION_MODULE = ModuleAvailability(
    module="M08",
    name="Smart irrigation management",
    status="not_integrated",
    reason="M08 smart irrigation management is not implemented yet.",
)
WATER_MODULE = ModuleAvailability(
    module="M09",
    name="Water tank and flow management",
    status="not_integrated",
    reason="M09 water tank and flow management is not implemented yet.",
)
POWER_MODULE = ModuleAvailability(
    module="M10",
    name="Battery and solar management",
    status="not_integrated",
    reason="M10 battery and solar management is not implemented yet.",
)
LOCATION_MODULE = ModuleAvailability(
    module="M07",
    name="GPS tracking and mapping",
    status="available",
    reason=None,
)
ALERT_INTEGRATIONS = [
    ModuleAvailability(
        module="M13",
        name="Alert and notification management",
        status="not_integrated",
        reason="M13 alert and notification management is not implemented yet.",
    ),
    ModuleAvailability(
        module="M17",
        name="Fault and safety management",
        status="not_integrated",
        reason="M17 fault and safety management is not implemented yet.",
    ),
]

# ---------------------------------------------------------------------------
# Activity feed allowlists
# ---------------------------------------------------------------------------

_EVENT_CATEGORIES: dict[str, str] = {
    "account_created": "account",
    "account_updated": "account",
    "account_status_changed": "account",
    "account_deleted": "account",
    "role_assigned": "role",
    "role_created": "role",
    "role_updated": "role",
    "role_permissions_updated": "role",
    "robot_registered": "robot",
    "robot_updated": "robot",
    "robot_status_changed": "robot",
    "robot_operational_status_changed": "robot",
    "robot_user_assigned": "robot",
    "robot_user_removed": "robot",
    "device_registered": "device",
    "device_updated": "device",
    "device_status_changed": "device",
    "device_associated": "association",
    "device_replaced": "association",
    "device_association_released": "association",
    "device_credential_rotated": "credential",
    "device_credential_revoked": "credential",
}

_EVENT_LABELS: dict[str, str] = {
    "account_created": "Account created",
    "account_updated": "Account updated",
    "account_status_changed": "Account status changed",
    "account_deleted": "Account deleted",
    "role_assigned": "Role assigned",
    "role_created": "Role created",
    "role_updated": "Role updated",
    "role_permissions_updated": "Role permissions updated",
    "robot_registered": "Robot registered",
    "robot_updated": "Robot updated",
    "robot_status_changed": "Robot status changed",
    "robot_operational_status_changed": "Robot operational status changed",
    "robot_user_assigned": "User assigned to robot",
    "robot_user_removed": "User removed from robot",
    "device_registered": "Device registered",
    "device_updated": "Device updated",
    "device_status_changed": "Device status changed",
    "device_associated": "Device associated with robot",
    "device_replaced": "Device replaced",
    "device_association_released": "Device association released",
    "device_credential_rotated": "Device credential rotated",
    "device_credential_revoked": "Device credential revoked",
}

_SAFE_REFERENCE = re.compile(r"^[A-Za-z0-9_.:-]{1,64}$")


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _utc(value: datetime | None) -> datetime | None:
    return ensure_utc(value)


def _scope(
    db: Session, actor: User
) -> tuple[set[int] | None, str]:
    """Return (allowed robot IDs or None for all, scope label)."""
    if robot_service.is_admin(actor):
        return None, "all"
    return robot_service.accessible_robot_ids(db, actor), "assigned_robots"


def _device_online(device: Device, timeout_seconds: int, now: datetime) -> bool:
    if device.status != "active" or device.last_seen_at is None:
        return False
    seen = ensure_utc(device.last_seen_at)
    return bool(seen and (now - seen).total_seconds() <= timeout_seconds)


def _communication_health(
    device: Device, settings, now: datetime
) -> tuple[bool, str]:
    online = _device_online(device, settings.heartbeat_timeout_seconds, now)
    if device.status != "active":
        return False, "disabled"
    if online:
        return True, "online"
    if device.last_seen_at is None:
        return False, "no_heartbeat"
    return False, "stale"


def _clock_for(db: Session) -> tuple[datetime, int, object]:
    settings = get_settings()
    return utcnow(), settings.heartbeat_timeout_seconds, settings


def _source_m01(actor: User) -> ModuleAvailability:
    return ModuleAvailability(
        module="M01",
        name="Authentication and user management",
        status="available",
        last_updated=_utc(actor.updated_at),
    )


def _source_m02(last_updated: datetime | None) -> ModuleAvailability:
    return ModuleAvailability(
        module="M02",
        name="Robot and device management",
        status="available",
        last_updated=_utc(last_updated),
    )


def _source_m04(last_updated: datetime | None) -> ModuleAvailability:
    return ModuleAvailability(
        module="M04",
        name="Soil monitoring",
        status="available",
        last_updated=_utc(last_updated),
    )


def _source_m05(last_updated: datetime | None) -> ModuleAvailability:
    return ModuleAvailability(
        module="M05",
        name="Environmental monitoring",
        status="available",
        last_updated=_utc(last_updated),
    )


def _source_m06(last_updated: datetime | None) -> ModuleAvailability:
    return ModuleAvailability(
        module="M06",
        name="Robot movement and control",
        status="available",
        last_updated=_utc(last_updated),
    )


def _safe_metadata(event: AuthAuditEvent) -> dict:
    if not event.metadata_json:
        return {}
    try:
        parsed = json.loads(event.metadata_json)
    except (TypeError, ValueError):
        return {}
    return parsed if isinstance(parsed, dict) else {}


def _safe_reference(value: object) -> str | None:
    if isinstance(value, str) and _SAFE_REFERENCE.match(value):
        return value
    return None


def _activity_item(
    event: AuthAuditEvent, actor_username: str | None
) -> ActivityItem:
    meta = _safe_metadata(event)
    robot_uid = _safe_reference(meta.get("robot_uid"))
    device_id = _safe_reference(meta.get("device_id"))
    label = _EVENT_LABELS.get(event.event_type, "System activity")
    references = []
    if robot_uid:
        references.append(f"robot {robot_uid}")
    if device_id:
        references.append(f"device {device_id}")
    summary = label + (f" ({', '.join(references)})" if references else "")
    category = _EVENT_CATEGORIES.get(event.event_type, "account")
    return ActivityItem(
        id=event.id,
        event_type=event.event_type,
        category=category,
        summary=summary,
        actor_user_id=event.actor_user_id,
        actor_username=actor_username,
        target_user_id=event.target_user_id,
        robot_uid=robot_uid,
        device_id=device_id,
        occurred_at=_utc(event.created_at) or utcnow(),
    )


# ---------------------------------------------------------------------------
# Read services
# ---------------------------------------------------------------------------


def get_summary(db: Session, *, ctx: AuthContext) -> DashboardSummaryResponse:
    actor = ctx.user
    now, timeout_seconds, _settings = _clock_for(db)
    allowed, access_scope = _scope(db, actor)
    robots = dashboard_repo.robot_counts(
        db,
        allowed_robot_ids=allowed,
        timeout_seconds=timeout_seconds,
        now=now,
    )
    devices = dashboard_repo.device_counts(
        db,
        allowed_robot_ids=allowed,
        timeout_seconds=timeout_seconds,
        now=now,
    )
    m02_last = max(
        [
            value
            for value in (
                robots["last_updated"],
                devices["last_heartbeat_at"],
                devices["last_updated"],
            )
            if value is not None
        ],
        default=None,
    )
    soil_last = soil_repo.latest_received_at(db, allowed_robot_ids=allowed)
    environment_last = environment_repo.latest_received_at(
        db, allowed_robot_ids=allowed
    )
    movement_last = movement_repo.latest_command_updated_at(
        db, allowed_robot_ids=allowed
    )
    data_sources = [
        _source_m01(actor),
        _source_m02(m02_last),
        FARM_REGISTRY,
        _source_m04(soil_last),
        _source_m05(environment_last),
        _source_m06(movement_last),
        LOCATION_MODULE,
        IRRIGATION_MODULE,
        WATER_MODULE,
        POWER_MODULE,
        *ALERT_INTEGRATIONS,
    ]
    return DashboardSummaryResponse(
        generated_at=now,
        scope=DashboardScope(
            user_id=actor.id,
            username=actor.username,
            role=actor.primary_role_name or "",
            access_scope=access_scope,
        ),
        counts=SummaryCounts(
            farms_total=None,
            robots_total=robots["total"],
            robots_active=robots["active"],
            robots_inactive=robots["inactive"],
            robots_online=robots["online"],
            robots_offline=robots["total"] - robots["online"],
            devices_total=devices["total"],
            devices_active=devices["active"],
            devices_inactive=devices["inactive"],
            devices_online=devices["online"],
            devices_offline=devices["total"] - devices["online"],
            monitored_area_hectares=None,
            active_alerts=None,
        ),
        data_sources=data_sources,
    )


def get_farm_overview(db: Session, *, ctx: AuthContext) -> FarmOverviewResponse:
    actor = ctx.user
    now = utcnow()
    _allowed, access_scope = _scope(db, actor)
    profile = FarmerProfileSummary(
        user_id=actor.id,
        username=actor.username,
        full_name=actor.full_name,
        email=actor.email,
        role=actor.primary_role_name or "",
        account_status=actor.status,
        last_login_at=_utc(actor.last_login_at),
        registered_at=_utc(actor.created_at) or now,
    )
    return FarmOverviewResponse(
        generated_at=now,
        farmer=profile,
        farm_registry=FARM_REGISTRY,
        farms=[],
        total=None,
        access_scope=access_scope,
    )


def list_robot_overview(
    db: Session,
    *,
    ctx: AuthContext,
    limit: int,
    offset: int,
    status: str | None = None,
    operational_status: str | None = None,
    search: str | None = None,
) -> RobotOverviewResponse:
    actor = ctx.user
    if status is not None and status not in ROBOT_STATUSES:
        raise validation_error("status", "Invalid status")
    if (
        operational_status is not None
        and operational_status not in ROBOT_OPERATIONAL_STATUSES
    ):
        raise validation_error("operational_status", "Invalid operational status")
    now, timeout_seconds, _settings = _clock_for(db)
    allowed, _scope_name = _scope(db, actor)
    robots, total = robot_repo.list_robots(
        db,
        limit=limit,
        offset=offset,
        status=status,
        operational_status=operational_status,
        search=search.strip() if search else None,
        allowed_robot_ids=allowed,
    )
    device_map = dashboard_repo.active_devices_by_robot(db, [robot.id for robot in robots])
    items: list[RobotOverviewItem] = []
    for robot in robots:
        devices = device_map.get(robot.id, [])
        summaries = []
        online_any = False
        last_communication: datetime | None = None
        for device in devices:
            online = _device_online(device, timeout_seconds, now)
            online_any = online_any or (robot.status == "active" and online)
            seen = _utc(device.last_seen_at)
            if seen and (last_communication is None or seen > last_communication):
                last_communication = seen
            summaries.append(
                AssociatedDeviceSummary(
                    device_id=device.device_id,
                    name=device.name,
                    online=online,
                    last_seen_at=seen,
                    firmware_version=device.firmware_version,
                )
            )
        items.append(
            RobotOverviewItem(
                robot_uid=robot.robot_uid,
                name=robot.name,
                model=robot.model,
                registration_status=robot.status,
                operational_status=robot.operational_status,
                online=online_any,
                connectivity_status="online" if online_any else "offline",
                associated_devices=summaries,
                last_communication_at=last_communication,
                assigned_farm=None,
                farm_assignment_status="not_integrated",
                updated_at=_utc(robot.updated_at) or now,
            )
        )
    return RobotOverviewResponse(
        generated_at=now,
        farm_registry=FARM_REGISTRY,
        heartbeat_timeout_seconds=timeout_seconds,
        items=items,
        total=total,
        limit=limit,
        offset=offset,
    )


def list_device_overview(
    db: Session,
    *,
    ctx: AuthContext,
    limit: int,
    offset: int,
    status: str | None = None,
    device_type: str | None = None,
    online: bool | None = None,
    search: str | None = None,
) -> DeviceOverviewResponse:
    actor = ctx.user
    if status is not None and status not in ("active", "inactive"):
        raise validation_error("status", "Invalid status")
    if device_type is not None and device_type not in DEVICE_TYPES:
        raise validation_error("device_type", "Invalid device type")
    now, timeout_seconds, settings = _clock_for(db)
    allowed, _scope_name = _scope(db, actor)
    rows, total = dashboard_repo.list_devices_for_overview(
        db,
        allowed_robot_ids=allowed,
        limit=limit,
        offset=offset,
        status=status,
        device_type=device_type,
        online=online,
        search=search.strip() if search else None,
        timeout_seconds=timeout_seconds,
        now=now,
    )
    items: list[DeviceOverviewItem] = []
    for device, robot_uid, robot_name in rows:
        is_online, health = _communication_health(device, settings, now)
        items.append(
            DeviceOverviewItem(
                device_id=device.device_id,
                name=device.name,
                device_type=device.device_type,
                registration_status=device.status,
                associated_robot=(
                    AssociatedRobotSummary(robot_uid=robot_uid, name=robot_name)
                    if robot_uid and robot_name
                    else None
                ),
                online=is_online,
                connectivity_status="online" if is_online else "offline",
                communication_health=health,
                last_heartbeat_at=_utc(device.last_seen_at),
                firmware_version=device.firmware_version,
            )
        )
    return DeviceOverviewResponse(
        generated_at=now,
        heartbeat_timeout_seconds=timeout_seconds,
        items=items,
        total=total,
        limit=limit,
        offset=offset,
    )


def get_soil_overview(db: Session, *, ctx: AuthContext) -> SoilOverviewResponse:
    now = utcnow()
    allowed, _scope_label = _scope(db, ctx.user)
    rows = soil_service.latest_soil_rows_for_scope(
        db, allowed_robot_ids=allowed, now=now
    )
    items = []
    last_updated = None
    for device, reading, freshness, _age in rows:
        if reading is not None:
            received = _utc(reading.received_at)
            if received is not None and (
                last_updated is None or received > last_updated
            ):
                last_updated = received
        calibration = reading.calibration if reading is not None else None
        moisture_raw = reading.soil_moisture_raw if reading is not None else None
        ph_raw = reading.soil_ph_raw if reading is not None else None
        moisture_calibrated = (
            reading.soil_moisture_calibrated if reading is not None else None
        )
        ph_calibrated = reading.soil_ph_calibrated if reading is not None else None
        items.append(
            SoilLatestReading(
                device_id=device.device_id,
                soil_moisture_percent=(
                    moisture_calibrated
                    if moisture_calibrated is not None
                    else moisture_raw
                ),
                soil_ph=ph_calibrated if ph_calibrated is not None else ph_raw,
                soil_moisture_raw=moisture_raw,
                soil_ph_raw=ph_raw,
                soil_moisture_calibrated=moisture_calibrated,
                soil_ph_calibrated=ph_calibrated,
                calibration_date=(
                    calibration.calibrated_at if calibration is not None else None
                ),
                recorded_at=reading.recorded_at if reading is not None else None,
                source=reading.source if reading is not None else None,
                sensor_available=(
                    reading is not None
                    and (moisture_raw is not None or ph_raw is not None)
                ),
                stale=freshness == "stale",
                freshness_status=freshness,
            )
        )
    return SoilOverviewResponse(
        generated_at=now,
        integration=_source_m04(last_updated),
        latest_readings=items,
        total=len(items),
    )


def get_environment_overview(
    db: Session, *, ctx: AuthContext
) -> EnvironmentOverviewResponse:
    now = utcnow()
    allowed, _scope_label = _scope(db, ctx.user)
    rows = environment_service.latest_environment_rows_for_scope(
        db, allowed_robot_ids=allowed, now=now
    )
    items = []
    last_updated = None
    for device, reading, freshness, _age in rows:
        if reading is not None:
            received = _utc(reading.received_at)
            if received is not None and (
                last_updated is None or received > last_updated
            ):
                last_updated = received
        temperature = reading.temperature_c if reading is not None else None
        humidity = (
            reading.humidity_percent if reading is not None else None
        )
        rain = reading.rain_status if reading is not None else None
        items.append(
            EnvironmentLatestReading(
                device_id=device.device_id,
                temperature_c=temperature,
                humidity_percent=humidity,
                rainfall_mm=None,
                rain_status=rain,
                recorded_at=reading.recorded_at if reading is not None else None,
                source=reading.source if reading is not None else None,
                sensor_available=(
                    reading is not None
                    and (
                        temperature is not None
                        or humidity is not None
                        or rain is not None
                    )
                ),
                stale=freshness == "stale",
                freshness_status=freshness,
            )
        )
    return EnvironmentOverviewResponse(
        generated_at=now,
        integration=_source_m05(last_updated),
        latest_readings=items,
        total=len(items),
    )


def get_irrigation_overview(
    db: Session, *, ctx: AuthContext
) -> IrrigationOverviewResponse:
    return IrrigationOverviewResponse(
        generated_at=utcnow(),
        integration=IRRIGATION_MODULE,
        irrigation_system_status=None,
        pump_status=None,
        recent_activities=[],
        latest_activity_at=None,
    )


def get_water_overview(db: Session, *, ctx: AuthContext) -> WaterOverviewResponse:
    return WaterOverviewResponse(
        generated_at=utcnow(),
        integration=WATER_MODULE,
        tank_level_percent=None,
        water_available_liters=None,
        flow_rate_liters_per_minute=None,
        consumption_summary=None,
        last_updated=None,
    )


def get_power_overview(db: Session, *, ctx: AuthContext) -> PowerOverviewResponse:
    return PowerOverviewResponse(
        generated_at=utcnow(),
        integration=POWER_MODULE,
        battery_percentage=None,
        battery_voltage=None,
        solar_charging_status=None,
        power_system_health=None,
        last_updated=None,
    )


def get_location_overview(
    db: Session, *, ctx: AuthContext
) -> LocationOverviewResponse:
    from app.services.location_service import (
        get_location_overview_data,
        list_robot_location_states,
    )

    now = utcnow()
    fb, zones, sensor_positions, _robot_locs, last_update = get_location_overview_data(
        db, actor=ctx.user
    )
    states = list_robot_location_states(db, actor=ctx.user, now=now)
    zone_count = len(zones)
    sensor_count = len(sensor_positions)
    rl_items = []
    for robot, rl, _age, freshness, online, status in states:
        if rl is None:
            continue
        rl_items.append(
            RobotLocationItem(
                robot_uid=robot.robot_uid,
                latitude=rl.latitude,
                longitude=rl.longitude,
                accuracy_meters=rl.accuracy_meters,
                last_update_at=_utc(rl.received_at),
                location_available=True,
                online=online,
                location_status=status,
                freshness=freshness,
            )
        )
    latest_rl_item = None
    fresh = "no_data"
    latest_state = next((item for item in states if item[1] is not None), None)
    if latest_state is not None:
        robot, rl, _age, freshness, online, status = latest_state
        latest_rl_item = RobotLocationItem(
            robot_uid=robot.robot_uid,
            latitude=rl.latitude,
            longitude=rl.longitude,
            accuracy_meters=rl.accuracy_meters,
            last_update_at=_utc(rl.received_at),
            location_available=True,
            online=online,
            location_status=status,
            freshness=freshness,
        )
        fresh = freshness
    return LocationOverviewResponse(
        generated_at=now,
        integration=LOCATION_MODULE,
        farm_latitude=None,
        farm_longitude=None,
        farm_boundary_available=fb is not None,
        farm_boundary_id=fb.id if fb is not None else None,
        farm_area_sqm=fb.area_sqm if fb is not None else None,
        farm_area_acres=fb.area_acres if fb is not None else None,
        zone_count=zone_count,
        sensor_count=sensor_count,
        robot_locations=rl_items,
        latest_robot_location=latest_rl_item,
        last_location_update=_utc(last_update),
        location_available=fb is not None or len(rl_items) > 0,
        freshness=fresh,
    )


def get_alerts_overview(
    db: Session,
    *,
    ctx: AuthContext,
    limit: int,
    offset: int,
    severity: str | None = None,
    status: str | None = None,
) -> AlertsOverviewResponse:
    if severity is not None and severity not in ("info", "warning", "critical"):
        raise validation_error("severity", "Invalid severity")
    if status is not None and status not in ("active", "acknowledged", "cleared"):
        raise validation_error("status", "Invalid alert status")
    return AlertsOverviewResponse(
        generated_at=utcnow(),
        integrations=list(ALERT_INTEGRATIONS),
        items=[],
        total=None,
        active_alerts=None,
        critical_warnings=None,
        limit=limit,
        offset=offset,
    )


def list_recent_activities(
    db: Session,
    *,
    ctx: AuthContext,
    limit: int,
    offset: int,
    event_type: str | None = None,
    category: str | None = None,
) -> RecentActivitiesResponse:
    actor = ctx.user
    if event_type is not None and event_type not in _EVENT_CATEGORIES:
        raise validation_error("event_type", "Invalid event type")
    if category is not None and category not in set(_EVENT_CATEGORIES.values()):
        raise validation_error("category", "Invalid activity category")
    allowed, _scope_name = _scope(db, actor)
    event_types = list(_EVENT_CATEGORIES.keys())
    if event_type:
        event_types = [event_type]
    elif category:
        event_types = [
            name for name in event_types if _EVENT_CATEGORIES[name] == category
        ]
    robot_uids: list[str] | None = None
    device_ids: list[str] | None = None
    user_id: int | None = None
    if allowed is not None:
        user_id = actor.id
        robot_uids = dashboard_repo.accessible_robot_uids(db, allowed)
        device_ids = dashboard_repo.accessible_device_ids(db, allowed)
    rows, total = audit_repo.list_activity_events(
        db,
        limit=limit,
        offset=offset,
        event_types=event_types,
        event_type=event_type,
        user_id=user_id,
        robot_uids=robot_uids,
        device_ids=device_ids,
    )
    return RecentActivitiesResponse(
        generated_at=utcnow(),
        items=[_activity_item(event, username) for event, username in rows],
        total=total,
        limit=limit,
        offset=offset,
    )
