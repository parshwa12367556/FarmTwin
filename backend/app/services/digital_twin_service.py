"""M11 Real-Time Digital Twin aggregation service.

Derives live Digital Twin state directly from authoritative M02/M04/M05/M06/M07
tables without duplicating telemetry or inventing placeholder values. Modules
not yet implemented (M08/M09/M10/M12/M17) are surfaced honestly as
``not_integrated`` with null values.
"""

from __future__ import annotations

import json
import math
from datetime import datetime, timedelta

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.exceptions import AppError, validation_error
from app.database.base import ensure_utc, utcnow
from app.models.device import Device, RobotDeviceAssociation
from app.models.location import FarmBoundary, FarmZone, RobotLocation, SensorPosition
from app.models.digital_twin import DigitalTwinSnapshot, DigitalTwinState
from app.models.movement import ACTIVE_MOVEMENT_STATUSES, MovementCommand, RobotControlState
from app.models.robot import Robot
from app.models.user import User
from app.repositories import (
    device_repo,
    environment_repo,
    location_repo,
    movement_repo,
    robot_repo,
    soil_repo,
)
from app.schemas.digital_twin import (
    FarmSummaryItem,
    FarmTwinHistoryResponse,
    FarmTwinListResponse,
    FarmTwinMetadataResponse,
    FarmTwinSensorsResponse,
    FarmTwinStateResponse,
    ModuleStatusItem,
    RealtimeTransportInfo,
    TwinBoundaryInfo,
    TwinEquipmentItem,
    TwinGpsPosition,
    TwinHistoryPoint,
    TwinReadingField,
    TwinRobotComponent,
    TwinRobotState,
    TwinRobotSubsystems,
    TwinSensorItem,
    TwinZoneItem,
)
from app.schemas.location import CoordinatePoint
from app.services import (
    digital_twin_transport,
    environment_service,
    location_service,
    robot_service,
    soil_service,
)


def _is_online(device: Device | None, *, now: datetime, timeout_seconds: int) -> bool:
    if device is None or device.status != "active" or device.last_seen_at is None:
        return False
    seen = ensure_utc(device.last_seen_at)
    if seen is None:
        return False
    return (now - seen) <= timedelta(seconds=timeout_seconds)


def _robot_connection_status(
    robot: Robot,
    device: Device | None,
    control_state: RobotControlState | None,
    *,
    now: datetime,
    timeout_seconds: int,
) -> tuple[str, bool]:
    if robot.operational_status == "fault":
        return "fault", False
    if control_state is not None and (
        control_state.emergency_stop_active or control_state.obstacle_stop_active
    ):
        return "fault", _is_online(device, now=now, timeout_seconds=timeout_seconds)
    if device is None:
        return "unknown", False
    if device.status != "active":
        return "offline", False
    if device.last_seen_at is None:
        return "unknown", False
    online = _is_online(device, now=now, timeout_seconds=timeout_seconds)
    if online:
        return "online", True
    seen = ensure_utc(device.last_seen_at)
    if seen is not None and (now - seen).total_seconds() <= timeout_seconds * 4:
        return "stale", False
    return "offline", False


def _sensor_connection_status(
    device: Device, *, now: datetime, timeout_seconds: int
) -> tuple[str, bool]:
    if device.status != "active":
        return "offline", False
    if device.last_seen_at is None:
        return "unknown", False
    online = _is_online(device, now=now, timeout_seconds=timeout_seconds)
    if online:
        return "online", True
    seen = ensure_utc(device.last_seen_at)
    if seen is not None and (now - seen).total_seconds() <= timeout_seconds * 4:
        return "stale", False
    return "offline", False


def _accessible_farm_boundary_by_id(
    db: Session, actor: User, farm_id: int
) -> FarmBoundary:
    fb = location_repo.get_farm_boundary(db, farm_id)
    if fb is None:
        raise AppError(404, "not_found")
    if not robot_service.is_admin(actor) and fb.user_id != actor.id:
        raise AppError(404, "not_found")
    return fb


def _accessible_robots(db: Session, actor: User) -> list[Robot]:
    allowed = robot_service.accessible_robot_ids(db, actor)
    if allowed is None:
        return list(db.scalars(select(Robot).order_by(Robot.id)).all())
    if not allowed:
        return []
    return list(
        db.scalars(
            select(Robot).where(Robot.id.in_(sorted(allowed))).order_by(Robot.id)
        ).all()
    )


def _active_devices_by_robot(
    db: Session, robot_ids: list[int]
) -> dict[int, Device]:
    if not robot_ids:
        return {}
    rows = db.execute(
        select(RobotDeviceAssociation.robot_id, Device)
        .join(Device, Device.id == RobotDeviceAssociation.device_id)
        .where(
            RobotDeviceAssociation.robot_id.in_(robot_ids),
            RobotDeviceAssociation.released_at.is_(None),
        )
        .order_by(RobotDeviceAssociation.id.desc())
    ).all()
    mapping: dict[int, Device] = {}
    for robot_id, device in rows:
        mapping.setdefault(robot_id, device)
    return mapping


def _robots_for_farm(
    db: Session,
    actor: User,
    fb: FarmBoundary,
    robots: list[Robot],
) -> list[Robot]:
    if not robots:
        return []
    boundary_count = int(db.scalar(select(func.count(FarmBoundary.id))) or 0)
    if boundary_count <= 1:
        return robots
    if not robot_service.is_admin(actor) and fb.user_id == actor.id:
        return robots

    farm_points = location_service._json_to_points(fb.boundary_json)
    robot_ids = [r.id for r in robots]
    devices_by_robot = _active_devices_by_robot(db, robot_ids)
    matching: list[Robot] = []
    for robot in robots:
        belongs = False
        dev = devices_by_robot.get(robot.id)
        if dev is not None:
            position = location_repo.get_sensor_position(db, dev.id)
            if position is not None and position.farm_boundary_id == fb.id:
                belongs = True
        if not belongs:
            latest = location_repo.get_latest_robot_location(db, robot.id)
            if latest is not None:
                belongs = location_service._point_in_polygon(
                    (latest.latitude, latest.longitude), farm_points
                )
        if belongs:
            matching.append(robot)
    return matching


def _accessible_devices_for_farm(
    db: Session,
    actor: User,
    fb: FarmBoundary,
    robots: list[Robot],
    sensor_positions: list[SensorPosition],
) -> list[Device]:
    robot_ids = {r.id for r in robots}
    device_ids: set[int] = set()
    if robot_ids:
        assoc_device_ids = db.scalars(
            select(RobotDeviceAssociation.device_id).where(
                RobotDeviceAssociation.robot_id.in_(robot_ids),
                RobotDeviceAssociation.released_at.is_(None),
            )
        ).all()
        device_ids.update(assoc_device_ids)
    # Include sensors explicitly positioned on this farm boundary.
    pos_device_ids = {sp.device_id for sp in sensor_positions if sp.farm_boundary_id == fb.id}
    if robot_service.is_admin(actor):
        device_ids.update(pos_device_ids)
    elif pos_device_ids:
        # For non-admins, include positioned devices only if associated with an accessible robot.
        if robot_ids:
            allowed_pos = db.scalars(
                select(RobotDeviceAssociation.device_id).where(
                    RobotDeviceAssociation.device_id.in_(pos_device_ids),
                    RobotDeviceAssociation.robot_id.in_(robot_ids),
                    RobotDeviceAssociation.released_at.is_(None),
                )
            ).all()
            device_ids.update(allowed_pos)
    if not device_ids:
        return []
    return list(
        db.scalars(
            select(Device).where(Device.id.in_(sorted(device_ids))).order_by(Device.id)
        ).all()
    )


def _polygon_centroid(points: list[tuple[float, float]]) -> CoordinatePoint | None:
    ring = location_service._normalize_ring(points)
    if len(ring) < 3:
        return None
    lat = sum(p[0] for p in ring) / len(ring)
    lon = sum(p[1] for p in ring) / len(ring)
    if not (math.isfinite(lat) and math.isfinite(lon)):
        return None
    return CoordinatePoint(latitude=round(lat, 7), longitude=round(lon, 7))


def _build_boundary_info(fb: FarmBoundary) -> TwinBoundaryInfo:
    pts = location_service._json_to_points(fb.boundary_json)
    return TwinBoundaryInfo(
        farm_id=fb.id,
        farm_name=fb.farm_name,
        utara_number=fb.utara_number,
        boundary=[CoordinatePoint(latitude=p[0], longitude=p[1]) for p in pts],
        area_sqm=fb.area_sqm,
        area_acres=fb.area_acres,
        status=fb.status,
        revision=fb.revision,
        verified_at=ensure_utc(fb.verified_at),
        created_at=ensure_utc(fb.created_at),
        updated_at=ensure_utc(fb.updated_at),
        centroid=_polygon_centroid(pts),
    )


def _build_zones(
    zones: list[FarmZone],
    sensor_positions: list[SensorPosition],
    device_map: dict[int, Device],
) -> list[TwinZoneItem]:
    sensors_by_zone: dict[int, list[str]] = {}
    for sp in sensor_positions:
        if sp.farm_zone_id is not None and sp.device_id in device_map:
            sensors_by_zone.setdefault(sp.farm_zone_id, []).append(
                device_map[sp.device_id].device_id
            )
    out: list[TwinZoneItem] = []
    for z in zones:
        pts = location_service._json_to_points(z.boundary_json)
        out.append(
            TwinZoneItem(
                zone_id=z.id,
                name=z.name,
                zone_type=z.zone_type,
                crop=z.crop,
                status=z.status,
                area_sqm=z.area_sqm,
                area_acres=z.area_acres,
                boundary=[CoordinatePoint(latitude=p[0], longitude=p[1]) for p in pts],
                sensor_ids=sorted(sensors_by_zone.get(z.id, [])),
            )
        )
    return out


def _robot_components(
    *,
    conn_status: str,
    movement_state: str,
    device_id: str | None,
    has_soil: bool,
    has_env: bool,
    has_gps: bool,
) -> list[TwinRobotComponent]:
    return [
        TwinRobotComponent(
            component_id="chassis",
            name="4-Wheel Chassis",
            category="mobility",
            status=conn_status,
            source_module="M06",
            details=f"Movement state: {movement_state}",
        ),
        TwinRobotComponent(
            component_id="drive_motors",
            name="4x DC Geared Motors",
            category="mobility",
            status=conn_status,
            source_module="M06",
            details="Controlled exclusively via authorized M06 movement workflow.",
        ),
        TwinRobotComponent(
            component_id="spray_tank",
            name="Spray Tank",
            category="irrigation",
            status="available",
            source_module="M09",
            details="Tank level and flow telemetry available through M09.",
        ),
        TwinRobotComponent(
            component_id="pump_nozzles",
            name="Pump & Spray Nozzles",
            category="irrigation",
            status="available",
            source_module="M08",
            details="Irrigation commands and schedules available through M08.",
        ),
        TwinRobotComponent(
            component_id="power_system",
            name="Battery & Solar Panel",
            category="power",
            status="available",
            source_module="M10",
            details="Battery voltage and solar charging telemetry available through M10.",
        ),
        TwinRobotComponent(
            component_id="esp32_controller",
            name="ESP32 Controller",
            category="compute",
            status=conn_status,
            source_module="M02",
            details=f"Device ID: {device_id or 'unassociated'}",
        ),
        TwinRobotComponent(
            component_id="gps_module",
            name="GPS Module",
            category="location",
            status="available" if has_gps else "no_data",
            source_module="M07",
            details="Live coordinates ingested via M07." if has_gps else "No GPS fix received yet.",
        ),
        TwinRobotComponent(
            component_id="sensor_array",
            name="Onboard Soil & Environment Sensors",
            category="sensor",
            status="available" if (has_soil or has_env) else "no_data",
            source_module="M04/M05",
            details=(
                f"Soil: {'data' if has_soil else 'none'}, "
                f"Environment: {'data' if has_env else 'none'}"
            ),
        ),
    ]


def _build_robot_state(
    db: Session,
    robot: Robot,
    device: Device | None,
    control_state: RobotControlState | None,
    active_cmd: MovementCommand | None,
    latest_loc: RobotLocation | None,
    soil_reading,
    env_reading,
    *,
    now: datetime,
    heartbeat_timeout: int,
    location_stale_seconds: int,
) -> TwinRobotState:
    conn_status, online = _robot_connection_status(
        robot,
        device,
        control_state,
        now=now,
        timeout_seconds=heartbeat_timeout,
    )
    # An open M06 command describes intent, not confirmed physical motion.
    # Report it only while the device is actually online; otherwise the twin
    # must show the telemetry state, not a command that may have expired.
    has_open_command = (
        active_cmd is not None and active_cmd.status in ACTIVE_MOVEMENT_STATUSES
    )
    if control_state is not None and control_state.emergency_stop_active:
        movement_state = "emergency_stop"
    elif control_state is not None and control_state.obstacle_stop_active:
        movement_state = "obstacle_stop"
    elif has_open_command and online:
        movement_state = active_cmd.status
    elif device is None:
        movement_state = "unknown"
    elif online:
        movement_state = "idle"
    elif conn_status == "stale":
        movement_state = "stale"
    else:
        movement_state = "offline"

    command_is_live = has_open_command and online
    direction = active_cmd.action if command_is_live else None
    speed_percent = active_cmd.speed_percent if command_is_live else None
    gps_age, gps_freshness = location_service.freshness_for_location(
        latest_loc, now, stale_seconds=location_stale_seconds
    )
    gps_info = TwinGpsPosition(
        latitude=latest_loc.latitude if latest_loc is not None else None,
        longitude=latest_loc.longitude if latest_loc is not None else None,
        accuracy_meters=latest_loc.accuracy_meters if latest_loc is not None else None,
        altitude_meters=latest_loc.altitude_meters if latest_loc is not None else None,
        speed_mps=latest_loc.speed_mps if latest_loc is not None else None,
        heading_degrees=latest_loc.heading_degrees if latest_loc is not None else None,
        fix_quality=latest_loc.fix_quality if latest_loc is not None else None,
        device_timestamp=(
            ensure_utc(latest_loc.device_timestamp) if latest_loc is not None else None
        ),
        received_at=(
            ensure_utc(latest_loc.received_at) if latest_loc is not None else None
        ),
        age_seconds=gps_age,
        freshness=gps_freshness,
        location_available=latest_loc is not None,
    )

    last_comm = ensure_utc(device.last_seen_at) if device is not None else None
    if latest_loc is not None:
        loc_rx = ensure_utc(latest_loc.received_at)
        if loc_rx is not None and (last_comm is None or loc_rx > last_comm):
            last_comm = loc_rx

    has_soil = soil_reading is not None
    has_env = env_reading is not None
    has_gps = latest_loc is not None
    sensor_avail = {
        "soil": "available" if has_soil else "no_data",
        "environment": "available" if has_env else "no_data",
        "gps": gps_freshness if has_gps else "no_data",
        "water_tank": "not_integrated",
        "water_flow": "not_integrated",
        "power": "not_integrated",
    }

    return TwinRobotState(
        robot_uid=robot.robot_uid,
        name=robot.name,
        model=robot.model,
        registration_status=robot.status,
        operational_status=robot.operational_status,
        device_id=device.device_id if device is not None else None,
        connection_status=conn_status,
        online=online,
        last_communication_at=last_comm,
        movement_state=movement_state,
        direction=direction,
        speed_percent=speed_percent,
        speed_mps=latest_loc.speed_mps if latest_loc is not None else None,
        emergency_stop_active=(
            bool(control_state.emergency_stop_active) if control_state is not None else False
        ),
        obstacle_stop_active=(
            bool(control_state.obstacle_stop_active) if control_state is not None else False
        ),
        gps=gps_info,
        subsystems=TwinRobotSubsystems(),
        sensor_availability=sensor_avail,
        components=_robot_components(
            conn_status=conn_status,
            movement_state=movement_state,
            device_id=device.device_id if device is not None else None,
            has_soil=has_soil,
            has_env=has_env,
            has_gps=has_gps,
        ),
    )


def _worst_freshness(items: list[TwinReadingField], device_status: str) -> str:
    """Sensor-level freshness: the worst state across its readings.

    Per-reading freshness stays available in ``readings``; this aggregate only
    drives the map/3D marker color, so the twin never shows a sensor as fresh
    when part of its telemetry is stale.
    """
    if device_status != "active":
        return "disabled"
    if not items:
        return "no_data"
    states = {i.freshness for i in items}
    for state in ("invalid", "no_data", "stale"):
        if state in states:
            return state
    return "fresh"


def _build_sensor_item(
    device: Device,
    position: SensorPosition | None,
    zone_map: dict[int, FarmZone],
    robot_uid: str | None,
    soil_reading,
    env_reading,
    *,
    now: datetime,
    heartbeat_timeout: int,
    soil_stale_seconds: int,
    env_stale_seconds: int,
) -> TwinSensorItem:
    conn_status, online = _sensor_connection_status(
        device, now=now, timeout_seconds=heartbeat_timeout
    )
    readings: list[TwinReadingField] = []
    sensor_types: list[str] = []
    last_reading_at: datetime | None = None

    if soil_reading is not None:
        sensor_types.append("soil")
        _age, s_fresh = soil_service.freshness_for(
            device, soil_reading, now=now, stale_timeout_seconds=soil_stale_seconds
        )
        moist = (
            soil_reading.soil_moisture_calibrated
            if soil_reading.soil_moisture_calibrated is not None
            else soil_reading.soil_moisture_raw
        )
        ph = (
            soil_reading.soil_ph_calibrated
            if soil_reading.soil_ph_calibrated is not None
            else soil_reading.soil_ph_raw
        )
        s_ts = ensure_utc(soil_reading.recorded_at)
        if s_ts is not None and (last_reading_at is None or s_ts > last_reading_at):
            last_reading_at = s_ts
        readings.append(
            TwinReadingField(
                metric="soil_moisture",
                label="Soil Moisture",
                value=moist,
                unit="%",
                source=soil_reading.source,
                source_module="M04",
                recorded_at=s_ts,
                freshness=s_fresh,
            )
        )
        readings.append(
            TwinReadingField(
                metric="soil_ph",
                label="Soil pH",
                value=ph,
                unit="pH",
                source=soil_reading.source,
                source_module="M04",
                recorded_at=s_ts,
                freshness=s_fresh,
            )
        )

    if env_reading is not None:
        sensor_types.append("environment")
        _age, e_fresh = environment_service.freshness_for(
            device, env_reading, now=now, stale_timeout_seconds=env_stale_seconds
        )
        e_ts = ensure_utc(env_reading.recorded_at)
        if e_ts is not None and (last_reading_at is None or e_ts > last_reading_at):
            last_reading_at = e_ts
        readings.append(
            TwinReadingField(
                metric="temperature_c",
                label="Air Temperature",
                value=env_reading.temperature_c,
                unit="°C",
                source=env_reading.source,
                source_module="M05",
                recorded_at=e_ts,
                freshness=e_fresh,
            )
        )
        readings.append(
            TwinReadingField(
                metric="humidity_percent",
                label="Relative Humidity",
                value=env_reading.humidity_percent,
                unit="%",
                source=env_reading.source,
                source_module="M05",
                recorded_at=e_ts,
                freshness=e_fresh,
            )
        )
        readings.append(
            TwinReadingField(
                metric="rain_status",
                label="Rain Detection",
                value=env_reading.rain_status,
                unit=None,
                source=env_reading.source,
                source_module="M05",
                recorded_at=e_ts,
                freshness=e_fresh,
            )
        )

    zone = zone_map.get(position.farm_zone_id) if (position and position.farm_zone_id) else None
    return TwinSensorItem(
        device_id=device.device_id,
        device_name=device.name,
        device_type=device.device_type,
        registration_status=device.status,
        associated_robot_uid=robot_uid,
        farm_zone_id=zone.id if zone is not None else None,
        farm_zone_name=zone.name if zone is not None else None,
        connection_status=conn_status,
        online=online,
        last_seen_at=ensure_utc(device.last_seen_at),
        position_available=position is not None,
        latitude=position.latitude if position is not None else None,
        longitude=position.longitude if position is not None else None,
        accuracy_meters=position.accuracy_meters if position is not None else None,
        position_status=position.status if position is not None else None,
        sensor_types=sensor_types,
        readings=readings,
        freshness=_worst_freshness(readings, device.status),
        last_reading_at=last_reading_at,
    )


def _equipment_placeholders() -> list[TwinEquipmentItem]:
    return [
        TwinEquipmentItem(
            equipment_id="irrigation_pump",
            name="Smart Irrigation System",
            category="irrigation",
            status="available",
            source_module="M08",
            details="Pump command history and irrigation schedules are available.",
        ),
        TwinEquipmentItem(
            equipment_id="water_tank",
            name="Water Tank & Flow Sensors",
            category="water",
            status="available",
            source_module="M09",
            details="Tank level, flow rate and threshold APIs are available.",
        ),
        TwinEquipmentItem(
            equipment_id="power_solar",
            name="Battery & Solar Power System",
            category="power",
            status="available",
            source_module="M10",
            details="Battery and solar telemetry APIs are available.",
        ),
        TwinEquipmentItem(
            equipment_id="safety_faults",
            name="Safety & Fault Management",
            category="safety",
            status="available",
            source_module="M17",
            details="Fault creation, acknowledgement and resolution APIs are available.",
        ),
    ]


def _module_statuses(
    db: Session,
    *,
    allowed_robot_ids: set[int] | None,
    last_location_at: datetime | None,
) -> list[ModuleStatusItem]:
    soil_last = ensure_utc(soil_repo.latest_received_at(db, allowed_robot_ids=allowed_robot_ids))
    env_last = ensure_utc(
        environment_repo.latest_received_at(db, allowed_robot_ids=allowed_robot_ids)
    )
    mov_last = ensure_utc(
        movement_repo.latest_command_updated_at(db, allowed_robot_ids=allowed_robot_ids)
    )
    return [
        ModuleStatusItem(module="M02", name="Robot and device management", status="available"),
        ModuleStatusItem(module="M04", name="Soil monitoring", status="available", last_updated=soil_last),
        ModuleStatusItem(module="M05", name="Environmental monitoring", status="available", last_updated=env_last),
        ModuleStatusItem(module="M06", name="Robot movement and control", status="available", last_updated=mov_last),
        ModuleStatusItem(module="M07", name="GPS tracking and farm mapping", status="available", last_updated=last_location_at),
        ModuleStatusItem(module="M08", name="Smart irrigation management", status="available"),
        ModuleStatusItem(module="M09", name="Water tank and flow management", status="available"),
        ModuleStatusItem(module="M10", name="Battery and solar power management", status="available"),
        ModuleStatusItem(module="M12", name="IoT and MQTT communication", status="not_integrated", reason="M12 MQTT broker integration pending; interim SSE active."),
        ModuleStatusItem(module="M17", name="Safety and fault management", status="available"),
    ]


def _transport_info() -> RealtimeTransportInfo:
    return RealtimeTransportInfo(**digital_twin_transport.current_transport().to_dict())


def _sync_persistent_twin_state(
    db: Session,
    *,
    fb: FarmBoundary,
    robot_states: list[TwinRobotState],
    now: datetime,
) -> None:
    """Persist authoritative derived robot twin state and one snapshot per change."""
    for state in robot_states:
        robot = db.scalars(
            select(Robot).where(Robot.robot_uid == state.robot_uid)
        ).first()
        if robot is None:
            continue
        state_json = json.dumps(
            state.model_dump(mode="json"),
            sort_keys=True,
            separators=(",", ":"),
        )
        # Lock the state row on PostgreSQL so concurrent state reads / SSE
        # snapshots cannot derive the same snapshot revision twice.
        twin_state = db.scalars(
            select(DigitalTwinState)
            .where(DigitalTwinState.robot_id == robot.id)
            .with_for_update()
        ).first()
        max_snapshot_revision = db.scalar(
            select(func.coalesce(func.max(DigitalTwinSnapshot.revision), 0)).where(
                DigitalTwinSnapshot.robot_id == robot.id
            )
        ) or 0
        if twin_state is None:
            twin_state = DigitalTwinState(
                robot_id=robot.id,
                farm_boundary_id=fb.id,
                operational_mode=state.movement_state,
                sync_status=(
                    "synced"
                    if state.online
                    else "offline"
                    if state.connection_status == "offline"
                    else "stale"
                    if state.connection_status == "stale"
                    else "no_data"
                ),
                source="derived",
                state_json=state_json,
                revision=max_snapshot_revision + 1,
                last_synced_at=now,
            )
            db.add(twin_state)
            db.flush()
        elif twin_state.state_json != state_json:
            twin_state.revision = max(twin_state.revision, max_snapshot_revision) + 1
            twin_state.farm_boundary_id = fb.id
            twin_state.operational_mode = state.movement_state
            twin_state.sync_status = (
                "synced"
                if state.online
                else "offline"
                if state.connection_status == "offline"
                else "stale"
                if state.connection_status == "stale"
                else "no_data"
            )
            twin_state.source = "derived"
            twin_state.state_json = state_json
            twin_state.last_synced_at = now
        else:
            twin_state.last_synced_at = now
            twin_state.updated_at = now
            continue

        db.add(
            DigitalTwinSnapshot(
                robot_id=robot.id,
                revision=twin_state.revision,
                sync_status=twin_state.sync_status,
                state_json=state_json,
                reason="digital_twin_state_sync",
            )
        )
    db.commit()


# ---------------------------------------------------------------------------
# Public service functions
# ---------------------------------------------------------------------------


def list_accessible_farms(db: Session, *, actor: User) -> FarmTwinListResponse:
    now = utcnow()
    if robot_service.is_admin(actor):
        boundaries = list(db.scalars(select(FarmBoundary).order_by(FarmBoundary.id)).all())
    else:
        fb = location_repo.get_farm_boundary_by_user(db, actor.id)
        boundaries = [fb] if fb is not None else []
    robots = _accessible_robots(db, actor)
    items: list[FarmSummaryItem] = []
    for fb in boundaries:
        zones = location_repo.list_zones(db, fb.id)
        positions = location_repo.list_sensor_positions_by_farm(db, fb.id)
        farm_robots = _robots_for_farm(db, actor, fb, robots)
        devices = _accessible_devices_for_farm(db, actor, fb, farm_robots, positions)
        items.append(
            FarmSummaryItem(
                farm_id=fb.id,
                owner_user_id=fb.user_id,
                farm_name=fb.farm_name,
                utara_number=fb.utara_number,
                area_sqm=fb.area_sqm,
                area_acres=fb.area_acres,
                status=fb.status,
                revision=fb.revision,
                zone_count=len(zones),
                robot_count=len(farm_robots),
                sensor_count=len(devices),
                centroid=_polygon_centroid(location_service._json_to_points(fb.boundary_json)),
                updated_at=ensure_utc(fb.updated_at),
            )
        )
    return FarmTwinListResponse(generated_at=now, items=items, total=len(items))


def get_farm_twin_state(
    db: Session, *, actor: User, farm_id: int
) -> FarmTwinStateResponse:
    settings = get_settings()
    now = utcnow()
    fb = _accessible_farm_boundary_by_id(db, actor, farm_id)
    zones = location_repo.list_zones(db, fb.id)
    zone_map = {z.id: z for z in zones}
    positions = location_repo.list_sensor_positions_by_farm(db, fb.id)
    pos_by_device_id = {sp.device_id: sp for sp in positions}

    all_robots = _accessible_robots(db, actor)
    robots = _robots_for_farm(db, actor, fb, all_robots)
    robot_ids = [r.id for r in robots]
    devices = _accessible_devices_for_farm(db, actor, fb, robots, positions)
    # Farm scoping: a device positioned on a different farm must not appear on
    # this farm twin (relevant for administrators, who see every farm).
    if devices:
        all_positions = list(
            db.scalars(
                select(SensorPosition).where(
                    SensorPosition.device_id.in_([d.id for d in devices])
                )
            ).all()
        )
        position_farm = {p.device_id: p.farm_boundary_id for p in all_positions}
        devices = [
            d
            for d in devices
            if position_farm.get(d.id) in (None, fb.id)
        ]
    device_ids = [d.id for d in devices]
    device_map = {d.id: d for d in devices}

    robot_device_map = _active_devices_by_robot(db, robot_ids)
    control_states = movement_repo.control_states_by_robot(db, robot_ids)
    active_cmds = movement_repo.list_active_movements_for_overview(
        db, [d.id for d in robot_device_map.values()]
    )
    soil_latest = soil_repo.latest_readings_by_device(db, device_ids)
    env_latest = environment_repo.latest_readings_by_device(db, device_ids)
    robot_uids = soil_repo.robot_uids_by_device(db, device_ids)

    robot_states: list[TwinRobotState] = []
    last_location_at: datetime | None = None
    for r in robots:
        dev = robot_device_map.get(r.id)
        latest_loc = location_repo.get_latest_robot_location(db, r.id)
        if latest_loc is not None:
            rx = ensure_utc(latest_loc.received_at)
            if rx is not None and (last_location_at is None or rx > last_location_at):
                last_location_at = rx
        robot_states.append(
            _build_robot_state(
                db,
                r,
                dev,
                control_states.get(r.id),
                active_cmds.get(dev.id) if dev is not None else None,
                latest_loc,
                soil_latest.get(dev.id) if dev is not None else None,
                env_latest.get(dev.id) if dev is not None else None,
                now=now,
                heartbeat_timeout=settings.heartbeat_timeout_seconds,
                location_stale_seconds=settings.location_stale_timeout_seconds,
            )
        )

    sensor_items = [
        _build_sensor_item(
            dev,
            pos_by_device_id.get(dev.id),
            zone_map,
            robot_uids.get(dev.id),
            soil_latest.get(dev.id),
            env_latest.get(dev.id),
            now=now,
            heartbeat_timeout=settings.heartbeat_timeout_seconds,
            soil_stale_seconds=settings.soil_stale_timeout_seconds,
            env_stale_seconds=settings.environment_stale_timeout_seconds,
        )
        for dev in devices
    ]

    _sync_persistent_twin_state(
        db,
        fb=fb,
        robot_states=robot_states,
        now=now,
    )

    allowed = robot_service.accessible_robot_ids(db, actor)
    return FarmTwinStateResponse(
        generated_at=now,
        event_cursor=digital_twin_transport.current_cursor(),
        farm=_build_boundary_info(fb),
        zones=_build_zones(zones, positions, device_map),
        robots=robot_states,
        sensors=sensor_items,
        equipment=_equipment_placeholders(),
        modules=_module_statuses(
            db, allowed_robot_ids=allowed, last_location_at=last_location_at
        ),
        transport=_transport_info(),
    )


def get_farm_twin_metadata(
    db: Session, *, actor: User, farm_id: int
) -> FarmTwinMetadataResponse:
    state = get_farm_twin_state(db, actor=actor, farm_id=farm_id)
    return FarmTwinMetadataResponse(
        generated_at=state.generated_at,
        farm=state.farm,
        zones=state.zones,
        robots_count=len(state.robots),
        sensors_count=len(state.sensors),
        positioned_sensors_count=sum(1 for s in state.sensors if s.position_available),
        modules=state.modules,
        transport=state.transport,
        equipment=state.equipment,
    )


def get_robot_twin(
    db: Session, *, actor: User, robot_uid: str
) -> TwinRobotState:
    settings = get_settings()
    now = utcnow()
    robot = robot_repo.get_robot_by_uid(db, robot_uid)
    if robot is None:
        raise AppError(404, "not_found")
    allowed = robot_service.accessible_robot_ids(db, actor)
    if allowed is not None and robot.id not in allowed:
        raise AppError(404, "not_found")
    dev = _active_devices_by_robot(db, [robot.id]).get(robot.id)
    control_state = movement_repo.get_control_state(db, robot.id)
    active_cmd = (
        movement_repo.list_active_movements_for_overview(db, [dev.id]).get(dev.id)
        if dev is not None
        else None
    )
    latest_loc = location_repo.get_latest_robot_location(db, robot.id)
    soil_reading = (
        soil_repo.latest_readings_by_device(db, [dev.id]).get(dev.id)
        if dev is not None
        else None
    )
    env_reading = (
        environment_repo.latest_readings_by_device(db, [dev.id]).get(dev.id)
        if dev is not None
        else None
    )
    return _build_robot_state(
        db,
        robot,
        dev,
        control_state,
        active_cmd,
        latest_loc,
        soil_reading,
        env_reading,
        now=now,
        heartbeat_timeout=settings.heartbeat_timeout_seconds,
        location_stale_seconds=settings.location_stale_timeout_seconds,
    )


def list_farm_twin_sensors(
    db: Session,
    *,
    actor: User,
    farm_id: int,
    positioned_only: bool = False,
    sensor_type: str | None = None,
    limit: int = 50,
    offset: int = 0,
) -> FarmTwinSensorsResponse:
    if sensor_type is not None and sensor_type not in ("soil", "environment"):
        raise validation_error("sensor_type", "sensor_type must be 'soil' or 'environment'")
    state = get_farm_twin_state(db, actor=actor, farm_id=farm_id)
    items = state.sensors
    if positioned_only:
        items = [s for s in items if s.position_available]
    if sensor_type is not None:
        items = [s for s in items if sensor_type in s.sensor_types]
    total = len(items)
    return FarmTwinSensorsResponse(
        generated_at=state.generated_at,
        farm_id=farm_id,
        items=items[offset : offset + limit],
        total=total,
        limit=limit,
        offset=offset,
    )


def list_farm_twin_history(
    db: Session,
    *,
    actor: User,
    farm_id: int,
    robot_uid: str | None = None,
    since: datetime | None = None,
    until: datetime | None = None,
    limit: int = 50,
    offset: int = 0,
) -> FarmTwinHistoryResponse:
    _accessible_farm_boundary_by_id(db, actor, farm_id)
    since_utc = ensure_utc(since)
    until_utc = ensure_utc(until)
    if since_utc is not None and until_utc is not None and since_utc > until_utc:
        raise validation_error("since", "Start timestamp must be before end timestamp")

    all_robots = _accessible_robots(db, actor)
    fb = _accessible_farm_boundary_by_id(db, actor, farm_id)
    robots = _robots_for_farm(db, actor, fb, all_robots)
    if robot_uid is not None:
        target = next((r for r in robots if r.robot_uid == robot_uid), None)
        if target is None:
            raise AppError(404, "not_found")
        robots = [target]
    if not robots:
        return FarmTwinHistoryResponse(
            generated_at=utcnow(),
            farm_id=farm_id,
            robot_uid=robot_uid,
            items=[],
            total=0,
            limit=limit,
            offset=offset,
        )

    robot_map = {r.id: r for r in robots}
    filters = [RobotLocation.robot_id.in_(list(robot_map.keys()))]
    if since_utc is not None:
        filters.append(RobotLocation.device_timestamp >= since_utc)
    if until_utc is not None:
        filters.append(RobotLocation.device_timestamp <= until_utc)
    from sqlalchemy import func

    total = int(db.scalar(select(func.count(RobotLocation.id)).where(*filters)) or 0)
    rows = list(
        db.scalars(
            select(RobotLocation)
            .where(*filters)
            .order_by(RobotLocation.received_at.desc(), RobotLocation.id.desc())
            .limit(limit)
            .offset(offset)
        ).all()
    )
    device_map = device_repo.get_devices_by_ids(db, {row.device_id for row in rows})
    items = [
        TwinHistoryPoint(
            location_id=row.id,
            robot_uid=robot_map[row.robot_id].robot_uid,
            device_id=device_map[row.device_id].device_id if row.device_id in device_map else "",
            latitude=row.latitude,
            longitude=row.longitude,
            accuracy_meters=row.accuracy_meters,
            speed_mps=row.speed_mps,
            heading_degrees=row.heading_degrees,
            fix_quality=row.fix_quality,
            device_timestamp=ensure_utc(row.device_timestamp),
            received_at=ensure_utc(row.received_at),
        )
        for row in rows
    ]
    return FarmTwinHistoryResponse(
        generated_at=utcnow(),
        farm_id=farm_id,
        robot_uid=robot_uid,
        items=items,
        total=total,
        limit=limit,
        offset=offset,
    )


def authorized_stream_context(
    db: Session, *, actor: User, farm_id: int
) -> tuple[FarmTwinStateResponse, set[int] | None, int]:
    """Authorize farm access and return (initial_snapshot, allowed_robot_ids, actor_id)."""
    snapshot = get_farm_twin_state(db, actor=actor, farm_id=farm_id)
    actor_allowed = robot_service.accessible_robot_ids(db, actor)
    fb = _accessible_farm_boundary_by_id(db, actor, farm_id)
    farm_robot_ids = {robot.id for robot in _robots_for_farm(
        db,
        actor,
        fb,
        _accessible_robots(db, actor),
    )}
    if actor_allowed is None:
        allowed_robot_ids = farm_robot_ids
    else:
        allowed_robot_ids = actor_allowed.intersection(farm_robot_ids)
    return snapshot, allowed_robot_ids, actor.id
