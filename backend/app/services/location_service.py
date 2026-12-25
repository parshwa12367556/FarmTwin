"""M07 GPS tracking and farm mapping service."""

from __future__ import annotations

import json
import math
from datetime import datetime, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.device_security import verify_device_secret
from app.core.exceptions import AppError, validation_error
from app.core.rate_limit import (
    enforce_device_auth_rate_limit,
    enforce_movement_device_rate_limit,
)
from app.database.base import ensure_utc, utcnow
from app.models.device import Device, DeviceCredential
from app.models.location import (
    FarmBoundary,
    FarmBoundaryRevision,
    FarmZone,
    RobotLocation,
    SensorPosition,
)
from app.models.robot import Robot
from app.models.user import User
from app.repositories import device_repo, location_repo, robot_repo
from app.schemas.location import (
    FarmBoundaryCreateRequest,
    FarmZoneCreateRequest,
    RobotLocationIngestRequest,
    SensorPositionUpsertRequest,
    CoordinatePoint,
)
from app.services import audit_service, device_service, robot_service
from app.repositories import robot_repo

MAX_POLYGON_POINTS = 2000
MIN_POLYGON_POINTS = 4


def _to_points(boundary) -> list[tuple[float, float]]:
    pts = []
    for p in boundary:
        pts.append((float(p.latitude), float(p.longitude)))
    return pts


def validate_polygon(points: list[tuple[float, float]]) -> None:
    if len(points) < MIN_POLYGON_POINTS:
        raise AppError(422, "invalid_polygon")
    if len(points) > MAX_POLYGON_POINTS:
        raise AppError(422, "polygon_too_complex")
    # closed polygon: last == first expected? We accept open list and close it.
    # duplicate consecutive
    for i in range(len(points) - 1):
        if points[i] == points[i + 1]:
            raise AppError(422, "duplicate_vertex")
    # range already validated by schema
    # self-intersection basic check
    segs = list(zip(points, points[1:] + [points[0]]))
    for i in range(len(segs)):
        for j in range(i + 2, len(segs)):
            if i == 0 and j == len(segs) - 1:
                continue
            if _segments_intersect(segs[i][0], segs[i][1], segs[j][0], segs[j][1]):
                raise AppError(422, "self_intersecting_polygon")
    area = calculate_area_sqm(points)
    if area <= 0:
        raise AppError(422, "zero_area_polygon")


def _segments_intersect(a, b, c, d) -> bool:
    def cross(o, a, b):
        return (a[0]-o[0])*(b[1]-o[1]) - (a[1]-o[1])*(b[0]-o[0])
    d1 = cross(c, d, a)
    d2 = cross(c, d, b)
    d3 = cross(a, b, c)
    d4 = cross(a, b, d)
    if ((d1 > 0) != (d2 > 0)) and ((d3 > 0) != (d4 > 0)):
        return True
    return False


def calculate_area_sqm(points: list[tuple[float, float]]) -> float:
    # Equirectangular projection: convert lat/lon to meters using cos of mean lat.
    if len(points) < 3:
        return 0.0
    # close polygon
    pts = points if points[0] == points[-1] else points + [points[0]]
    mean_lat = sum(p[0] for p in pts) / len(pts)
    kx = 111139.0 * math.cos(math.radians(mean_lat))
    ky = 111139.0
    xs = [p[1] * kx for p in pts]
    ys = [p[0] * ky for p in pts]
    area = 0.0
    for i in range(len(xs) - 1):
        area += xs[i] * ys[i + 1] - xs[i + 1] * ys[i]
    return abs(area) / 2.0


def _points_to_json(points) -> str:
    return json.dumps([{"latitude": p[0], "longitude": p[1]} for p in points])


def _json_to_points(s: str) -> list[tuple[float, float]]:
    data = json.loads(s)
    return [(float(d["latitude"]), float(d["longitude"])) for d in data]


def _accessible_farm_boundary(db: Session, actor: User) -> FarmBoundary | None:
    return location_repo.get_farm_boundary_by_user(db, actor.id)


def create_farm_boundary(db: Session, *, actor: User, payload: FarmBoundaryCreateRequest, ip_address=None) -> FarmBoundary:
    points = _to_points(payload.boundary)
    validate_polygon(points)
    existing = _accessible_farm_boundary(db, actor)
    if existing is not None:
        # create revision of old
        rev = FarmBoundaryRevision(
            farm_boundary_id=existing.id,
            revision=existing.revision,
            boundary_json=existing.boundary_json,
            area_sqm=existing.area_sqm,
            area_acres=existing.area_acres,
            status=existing.status,
            changed_by_user_id=actor.id,
            change_reason="superseded by new boundary",
        )
        location_repo.add_boundary_revision(db, rev)
        existing.farm_name = payload.farm_name
        existing.utara_number = payload.utara_number
        existing.boundary_json = _points_to_json(points)
        area = calculate_area_sqm(points)
        existing.area_sqm = area
        existing.area_acres = area / 4046.8564224
        existing.status = "draft"
        existing.verified_at = None
        existing.verified_by_user_id = None
        existing.revision = existing.revision + 1
        db.commit()
        db.refresh(existing)
        audit_service.record_event(db, "farm_boundary_updated", actor_user_id=actor.id, ip_address=ip_address, metadata={"farm_name": payload.farm_name})
        db.commit()
        return existing
    area = calculate_area_sqm(points)
    fb = FarmBoundary(
        user_id=actor.id,
        farm_name=payload.farm_name,
        utara_number=payload.utara_number,
        boundary_json=_points_to_json(points),
        area_sqm=area,
        area_acres=area / 4046.8564224,
        status="draft",
        revision=1,
    )
    location_repo.add_farm_boundary(db, fb)
    db.commit()
    db.refresh(fb)
    audit_service.record_event(db, "farm_boundary_created", actor_user_id=actor.id, ip_address=ip_address, metadata={"farm_name": payload.farm_name})
    db.commit()
    return fb


def verify_farm_boundary(db: Session, *, actor: User, current_password: str, ip_address=None) -> FarmBoundary:
    from app.services import robot_service
    robot_service.require_admin_with_reauth(actor, current_password)
    fb = _accessible_farm_boundary(db, actor)
    if fb is None:
        raise AppError(404, "not_found")
    fb.status = "verified"
    fb.verified_at = utcnow()
    fb.verified_by_user_id = actor.id
    db.commit()
    db.refresh(fb)
    audit_service.record_event(db, "farm_boundary_verified", actor_user_id=actor.id, ip_address=ip_address, metadata={"farm_boundary_id": fb.id})
    db.commit()
    return fb


def get_farm_boundary_for_user(db: Session, actor: User) -> FarmBoundary | None:
    return _accessible_farm_boundary(db, actor)


def list_boundary_revisions(db: Session, actor: User) -> list:
    fb = _accessible_farm_boundary(db, actor)
    if fb is None:
        return []
    return location_repo.list_boundary_revisions(db, fb.id)


def create_farm_zone(db: Session, *, actor: User, payload: FarmZoneCreateRequest, ip_address=None) -> FarmZone:
    fb = _accessible_farm_boundary(db, actor)
    if fb is None:
        raise AppError(409, "farm_boundary_required")
    points = _to_points(payload.boundary)
    validate_polygon(points)
    # zone must be within farm boundary
    farm_pts = _json_to_points(fb.boundary_json)
    if not _polygon_within(points, farm_pts):
        raise AppError(422, "zone_outside_farm")
    area = calculate_area_sqm(points)
    zone = FarmZone(
        farm_boundary_id=fb.id,
        name=payload.name,
        zone_type=payload.zone_type,
        crop=payload.crop,
        boundary_json=_points_to_json(points),
        area_sqm=area,
        area_acres=area / 4046.8564224,
        status="active",
    )
    location_repo.add_zone(db, zone)
    db.commit()
    db.refresh(zone)
    audit_service.record_event(db, "farm_zone_created", actor_user_id=actor.id, ip_address=ip_address, metadata={"zone": payload.name})
    db.commit()
    return zone


def _polygon_within(inner, outer) -> bool:
    # check all inner vertices inside outer (ray casting)
    for pt in inner:
        if not _point_in_polygon(pt, outer):
            return False
    return True


def _point_in_polygon(pt, poly) -> bool:
    x, y = pt[1], pt[0]
    # point on boundary counts as inside
    for i in range(len(poly)):
        j = (i + 1) % len(poly)
        xi, yi = poly[i][1], poly[i][0]
        xj, yj = poly[j][1], poly[j][0]
        # segment check
        if min(xi, xj) <= x <= max(xi, xj) and min(yi, yj) <= y <= max(yi, yj):
            cross = (x - xi) * (yj - yi) - (y - yi) * (xj - xi)
            if abs(cross) < 1e-9:
                return True
    inside = False
    j = len(poly) - 1
    for i in range(len(poly)):
        xi, yi = poly[i][1], poly[i][0]
        xj, yj = poly[j][1], poly[j][0]
        if ((yi > y) != (yj > y)) and (x < (xj - xi) * (y - yi) / (yj - yi) + xi):
            inside = not inside
        j = i
    return inside


def list_farm_zones(db: Session, actor: User) -> list[FarmZone]:
    fb = _accessible_farm_boundary(db, actor)
    if fb is None:
        return []
    return location_repo.list_zones(db, fb.id)


def update_farm_zone(db: Session, *, actor: User, zone_id: int, payload, ip_address=None) -> FarmZone:
    zone = location_repo.get_zone(db, zone_id)
    if zone is None:
        raise AppError(404, "not_found")
    fb = location_repo.get_farm_boundary(db, zone.farm_boundary_id)
    if fb is None or fb.user_id != actor.id:
        raise AppError(404, "not_found")
    if payload.name is not None:
        zone.name = payload.name
    if payload.zone_type is not None:
        zone.zone_type = payload.zone_type
    if payload.crop is not None:
        zone.crop = payload.crop
    if payload.status is not None:
        zone.status = payload.status
    db.commit()
    db.refresh(zone)
    audit_service.record_event(db, "farm_zone_updated", actor_user_id=actor.id, ip_address=ip_address, metadata={"zone_id": zone_id})
    db.commit()
    return zone


def deactivate_farm_zone(db: Session, *, actor: User, zone_id: int, ip_address=None) -> FarmZone:
    zone = location_repo.get_zone(db, zone_id)
    if zone is None:
        raise AppError(404, "not_found")
    fb = location_repo.get_farm_boundary(db, zone.farm_boundary_id)
    if fb is None or fb.user_id != actor.id:
        raise AppError(404, "not_found")
    zone.status = "inactive"
    db.commit()
    db.refresh(zone)
    audit_service.record_event(db, "farm_zone_deactivated", actor_user_id=actor.id, ip_address=ip_address, metadata={"zone_id": zone_id})
    db.commit()
    return zone


# ---- Robot GPS ----

def _auth_device(db, path_device_id, header_device_id, device_secret, source_ip):
    from app.services.movement_service import _authenticate_device
    return _authenticate_device(db, path_device_id=path_device_id, header_device_id=header_device_id, device_secret=device_secret, source_ip=source_ip)


def ingest_robot_location(db: Session, *, device_id: str, header_device_id, device_secret, payload: RobotLocationIngestRequest, source_ip=None):
    settings = get_settings()
    from app.core.rate_limit import enforce_device_auth_rate_limit, enforce_movement_device_rate_limit
    enforce_device_auth_rate_limit(source_ip)
    enforce_movement_device_rate_limit(device_id, source_ip)
    now = utcnow()
    device, credential = _auth_device(db, device_id, header_device_id, device_secret, source_ip)
    if payload.schema_version != "1":
        raise validation_error("schema_version", "Unsupported schema version")
    recorded_at = ensure_utc(payload.ts)
    if recorded_at is None:
        raise validation_error("ts", "Timestamp is required")
    if abs((now - recorded_at).total_seconds()) > settings.heartbeat_max_clock_skew_seconds:
        raise validation_error("ts", "Device timestamp is outside the allowed clock skew")
    # device must be associated with a robot
    assoc = device_repo.get_active_association_for_device(db, device.id)
    if assoc is None:
        raise AppError(409, "device_not_associated")
    robot = robot_repo.get_robot(db, assoc.robot_id)
    if robot is None:
        raise AppError(409, "device_not_associated")
    if location_repo.location_id_exists(db, payload.msg_id, device.id):
        audit_service.record_event(db, "robot_location_replayed", ip_address=source_ip, metadata={"device_id": device.device_id, "msg_id": payload.msg_id})
        db.commit()
        raise AppError(409, "replay_detected")
    rl = RobotLocation(
        robot_id=robot.id,
        device_id=device.id,
        message_id=payload.msg_id,
        schema_version=payload.schema_version,
        latitude=payload.latitude,
        longitude=payload.longitude,
        accuracy_meters=payload.accuracy_meters,
        altitude_meters=payload.altitude_meters,
        speed_mps=payload.speed_mps,
        heading_degrees=payload.heading_degrees,
        fix_quality=payload.fix_quality,
        device_timestamp=recorded_at,
        received_at=now,
    )
    location_repo.add_robot_location(db, rl)
    device.last_seen_at = now
    if source_ip:
        device.last_ip = source_ip[:64]
    credential.last_used_at = now
    db.commit()
    db.refresh(rl)
    audit_service.record_event(db, "robot_location_ingested", ip_address=source_ip, metadata={"robot_uid": robot.robot_uid, "device_id": device.device_id, "msg_id": payload.msg_id})
    db.commit()
    try:
        from app.core.location_events import publish_location_event
        publish_location_event({
            "type": "location.updated",
            "robot_uid": robot.robot_uid,
            "device_id": device.device_id,
            "latitude": rl.latitude,
            "longitude": rl.longitude,
            "accuracy_meters": rl.accuracy_meters,
            "received_at": rl.received_at.isoformat(),
            "device_timestamp": rl.device_timestamp.isoformat(),
            "freshness": "fresh",
        })
    except Exception:
        pass
    return rl, robot


def _freshness_for_location(rl: RobotLocation | None, now: datetime, stale_seconds: int = 300) -> tuple[int | None, str]:
    if rl is None:
        return None, "no_data"
    age = int((now - ensure_utc(rl.received_at)).total_seconds())
    if age <= stale_seconds:
        return age, "fresh"
    return age, "stale"


def get_latest_robot_location(db: Session, *, actor: User, robot_uid: str):
    robot = robot_repo.get_robot_by_uid(db, robot_uid)
    if robot is None:
        raise AppError(404, "not_found")
    # access check
    allowed = robot_service.accessible_robot_ids(db, actor)
    if allowed is not None and robot.id not in allowed:
        raise AppError(404, "not_found")
    rl = location_repo.get_latest_robot_location(db, robot.id)
    now = utcnow()
    age, status = _freshness_for_location(rl, now)
    return rl, robot, age, status


def list_robot_location_history(db: Session, *, actor: User, robot_uid: str, limit, offset, since=None, until=None):
    robot = robot_repo.get_robot_by_uid(db, robot_uid)
    if robot is None:
        raise AppError(404, "not_found")
    allowed = robot_service.accessible_robot_ids(db, actor)
    if allowed is not None and robot.id not in allowed:
        raise AppError(404, "not_found")
    items, total = location_repo.list_robot_locations(db, robot.id, limit=limit, offset=offset, since=since, until=until)
    return items, total, robot


# ---- Sensor positions ----

def upsert_sensor_position(db: Session, *, actor: User, device_id: str, payload: SensorPositionUpsertRequest, ip_address=None) -> SensorPosition:
    device = device_repo.get_device_by_public_id(db, device_id)
    if device is None:
        raise AppError(404, "not_found")
    from app.services.device_service import ensure_device_access
    ensure_device_access(db, actor, device)
    fb = _accessible_farm_boundary(db, actor)
    farm_boundary_id = fb.id if fb is not None else None
    farm_zone_id = None
    if payload.farm_zone_id is not None:
        zone = location_repo.get_zone(db, payload.farm_zone_id)
        if zone is None or (fb is not None and zone.farm_boundary_id != fb.id):
            raise AppError(404, "not_found")
        farm_zone_id = zone.id
    verified_at = None
    verified_by = None
    if payload.verify:
        from app.services.robot_service import require_admin_with_reauth
        require_admin_with_reauth(actor, payload.current_password)
        verified_at = utcnow()
        verified_by = actor.id
    sp = SensorPosition(
        device_id=device.id,
        farm_boundary_id=farm_boundary_id,
        farm_zone_id=farm_zone_id,
        latitude=payload.latitude,
        longitude=payload.longitude,
        accuracy_meters=payload.accuracy_meters,
        status="verified" if payload.verify else "draft",
        verified_at=verified_at,
        verified_by_user_id=verified_by,
    )
    result = location_repo.upsert_sensor_position(db, sp)
    db.commit()
    db.refresh(result)
    audit_service.record_event(db, "sensor_position_upserted", actor_user_id=actor.id, ip_address=ip_address, metadata={"device_id": device_id})
    db.commit()
    return result


def list_sensor_positions(db: Session, actor: User) -> list[SensorPosition]:
    fb = _accessible_farm_boundary(db, actor)
    if fb is None:
        return []
    return location_repo.list_sensor_positions_by_farm(db, fb.id)


# ---- M03 integration ----

def get_location_overview_data(db: Session, *, actor: User):
    fb = _accessible_farm_boundary(db, actor)
    zones = location_repo.list_zones(db, fb.id) if fb is not None else []
    sensor_positions = location_repo.list_sensor_positions_by_farm(db, fb.id) if fb is not None else []
    # latest robot location across accessible robots
    from app.services import robot_service
    allowed_ids = robot_service.accessible_robot_ids(db, actor)
    if allowed_ids is None:
        robots = list(db.scalars(select(Robot)).all())
    else:
        robots = [robot_repo.get_robot(db, rid) for rid in allowed_ids if robot_repo.get_robot(db, rid) is not None]
    robot_locs = []
    last_update = None
    for r in robots:
        rl = location_repo.get_latest_robot_location(db, r.id)
        if rl is not None:
            age, status = _freshness_for_location(rl, utcnow())
            robot_locs.append((r, rl, age, status))
            if last_update is None or rl.received_at > last_update:
                last_update = rl.received_at
    return fb, zones, sensor_positions, robot_locs, last_update