"""M07 GPS tracking and farm mapping service."""

from __future__ import annotations

import json
import logging
import math
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.exceptions import AppError, validation_error
from app.core.location_events import publish_location_event
from app.core.rate_limit import (
    enforce_device_auth_rate_limit,
    enforce_location_ingest_rate_limit,
)
from app.database.base import ensure_utc, utcnow
from app.models.location import (
    FarmBoundary,
    FarmBoundaryRevision,
    FarmZone,
    RobotLocation,
    SensorPosition,
)
from app.models.robot import Robot
from app.models.user import User
from app.repositories import dashboard_repo, device_repo, location_repo, robot_repo
from app.schemas.location import (
    FarmBoundaryCreateRequest,
    FarmBoundaryUpdateRequest,
    FarmZoneCreateRequest,
    FarmZoneUpdateRequest,
    RobotLocationIngestRequest,
    SensorPositionUpsertRequest,
)
from app.services import audit_service, device_service, movement_service, robot_service

logger = logging.getLogger("farmtwin.m07")

MAX_POLYGON_POINTS = 2000
MIN_POLYGON_POINTS = 4
SQM_PER_ACRE = 4046.8564224
_EPSILON = 1e-12


def _to_points(boundary) -> list[tuple[float, float]]:
    return [(float(p.latitude), float(p.longitude)) for p in boundary]


def _normalize_ring(points: list[tuple[float, float]]) -> list[tuple[float, float]]:
    """Strip a single explicit closing vertex when last == first."""
    if len(points) >= 2 and points[0] == points[-1]:
        return points[:-1]
    return list(points)


def _on_segment(a: tuple[float, float], b: tuple[float, float], p: tuple[float, float]) -> bool:
    return (
        min(a[0], b[0]) - _EPSILON <= p[0] <= max(a[0], b[0]) + _EPSILON
        and min(a[1], b[1]) - _EPSILON <= p[1] <= max(a[1], b[1]) + _EPSILON
    )


def _segments_intersect(
    a: tuple[float, float],
    b: tuple[float, float],
    c: tuple[float, float],
    d: tuple[float, float],
) -> bool:
    def cross(o: tuple[float, float], p: tuple[float, float], q: tuple[float, float]) -> float:
        return (p[0] - o[0]) * (q[1] - o[1]) - (p[1] - o[1]) * (q[0] - o[0])

    d1 = cross(c, d, a)
    d2 = cross(c, d, b)
    d3 = cross(a, b, c)
    d4 = cross(a, b, d)

    if ((d1 > _EPSILON and d2 < -_EPSILON) or (d1 < -_EPSILON and d2 > _EPSILON)) and (
        (d3 > _EPSILON and d4 < -_EPSILON) or (d3 < -_EPSILON and d4 > _EPSILON)
    ):
        return True

    if abs(d1) <= _EPSILON and _on_segment(c, d, a):
        return True
    if abs(d2) <= _EPSILON and _on_segment(c, d, b):
        return True
    if abs(d3) <= _EPSILON and _on_segment(a, b, c):
        return True
    if abs(d4) <= _EPSILON and _on_segment(a, b, d):
        return True
    return False


def validate_polygon(points: list[tuple[float, float]]) -> None:
    if len(points) < MIN_POLYGON_POINTS:
        raise AppError(422, "invalid_polygon")
    if len(points) > MAX_POLYGON_POINTS:
        raise AppError(422, "polygon_too_complex")
    # Reject consecutive duplicate vertices before stripping explicit closure.
    for i in range(len(points) - 1):
        if points[i] == points[i + 1]:
            raise AppError(422, "duplicate_vertex")
    ring = _normalize_ring(points)
    if len(ring) < 3:
        raise AppError(422, "invalid_polygon")
    # Reject non-consecutive duplicate vertices (figure-eight / pinched rings).
    if len(set(ring)) != len(ring):
        raise AppError(422, "duplicate_vertex")
    # Check non-adjacent edge intersections (including collinear overlaps).
    n = len(ring)
    segs = [(ring[i], ring[(i + 1) % n]) for i in range(n)]
    for i in range(n):
        for j in range(i + 2, n):
            if i == 0 and j == n - 1:
                continue
            if _segments_intersect(segs[i][0], segs[i][1], segs[j][0], segs[j][1]):
                raise AppError(422, "self_intersecting_polygon")
    area = calculate_area_sqm(ring)
    if area <= 0:
        raise AppError(422, "zero_area_polygon")


def calculate_area_sqm(points: list[tuple[float, float]]) -> float:
    """Calculate polygon area in square meters using equirectangular projection.

    This is the stored FarmTwin area method (mean-latitude scaling). It is
    accurate for farm-scale parcels; see ``calculate_area_sqm_geodesic`` for
    the spherical reference used in tests and documentation.
    """
    ring = _normalize_ring(points)
    if len(ring) < 3:
        return 0.0
    pts = ring + [ring[0]]
    mean_lat = sum(p[0] for p in ring) / len(ring)
    kx = 111139.0 * math.cos(math.radians(mean_lat))
    ky = 111139.0
    xs = [p[1] * kx for p in pts]
    ys = [p[0] * ky for p in pts]
    area = 0.0
    for i in range(len(xs) - 1):
        area += xs[i] * ys[i + 1] - xs[i + 1] * ys[i]
    return abs(area) / 2.0


EARTH_MEAN_RADIUS_M = 6371008.8


def calculate_area_sqm_geodesic(points: list[tuple[float, float]]) -> float:
    """Reference polygon area in square meters on a spherical Earth.

    Uses the spherical-excess (line-integral) formula on the mean Earth
    radius. This is a reference for accuracy checks only; stored boundary and
    zone areas remain on the existing equirectangular method for API
    compatibility. For authoritative land records or billing, use an
    ellipsoidal geodesic library (for example GeographicLib) instead.
    """
    ring = _normalize_ring(points)
    if len(ring) < 3:
        return 0.0
    total = 0.0
    for i in range(len(ring)):
        lat1, lon1 = ring[i]
        lat2, lon2 = ring[(i + 1) % len(ring)]
        phi1 = math.radians(lat1)
        phi2 = math.radians(lat2)
        dlon = math.radians(lon2 - lon1)
        # Normalize the longitude difference to [-pi, pi] across the antimeridian.
        if dlon > math.pi:
            dlon -= 2 * math.pi
        elif dlon < -math.pi:
            dlon += 2 * math.pi
        total += dlon * (math.sin(phi1) + math.sin(phi2))
    return abs(total) * (EARTH_MEAN_RADIUS_M ** 2) / 2.0


def _points_to_json(points: list[tuple[float, float]]) -> str:
    return json.dumps([{"latitude": p[0], "longitude": p[1]} for p in points])


def _json_to_points(raw: str) -> list[tuple[float, float]]:
    data = json.loads(raw)
    return [(float(d["latitude"]), float(d["longitude"])) for d in data]


def _accessible_farm_boundary(db: Session, actor: User) -> FarmBoundary | None:
    return location_repo.get_farm_boundary_by_user(db, actor.id)


def create_farm_boundary(
    db: Session,
    *,
    actor: User,
    payload: FarmBoundaryCreateRequest,
    ip_address: str | None = None,
) -> FarmBoundary:
    farm_name = payload.farm_name.strip()
    if not farm_name:
        raise validation_error("farm_name", "Farm name must not be blank")
    points = _to_points(payload.boundary)
    validate_polygon(points)
    area = calculate_area_sqm(points)
    existing = _accessible_farm_boundary(db, actor)
    if existing is not None:
        _ensure_zones_within_boundary(db, existing.id, points)
        reason = (
            payload.change_reason.strip()
            if payload.change_reason and payload.change_reason.strip()
            else "superseded by new boundary"
        )
        rev = FarmBoundaryRevision(
            farm_boundary_id=existing.id,
            revision=existing.revision,
            boundary_json=existing.boundary_json,
            area_sqm=existing.area_sqm,
            area_acres=existing.area_acres,
            status=existing.status,
            changed_by_user_id=actor.id,
            change_reason=reason,
        )
        location_repo.add_boundary_revision(db, rev)
        existing.farm_name = farm_name
        existing.utara_number = payload.utara_number.strip() if payload.utara_number else None
        existing.boundary_json = _points_to_json(points)
        existing.area_sqm = area
        existing.area_acres = area / SQM_PER_ACRE
        existing.status = "draft"
        existing.verified_at = None
        existing.verified_by_user_id = None
        existing.revision = existing.revision + 1
        audit_service.record_event(
            db,
            "farm_boundary_updated",
            actor_user_id=actor.id,
            ip_address=ip_address,
            metadata={"farm_name": farm_name, "revision": existing.revision},
        )
        db.commit()
        db.refresh(existing)
        try:
            publish_location_event(
                {
                    "type": "boundary.updated",
                    "farm_id": existing.id,
                    "revision": existing.revision,
                    "status": existing.status,
                },
                farm_owner_user_id=existing.user_id,
                farm_id=existing.id,
            )
        except Exception as exc:
            logger.debug("boundary_event_publish_failed: %s", exc)
        return existing
    fb = FarmBoundary(
        user_id=actor.id,
        farm_name=farm_name,
        utara_number=payload.utara_number.strip() if payload.utara_number else None,
        boundary_json=_points_to_json(points),
        area_sqm=area,
        area_acres=area / SQM_PER_ACRE,
        status="draft",
        revision=1,
    )
    location_repo.add_farm_boundary(db, fb)
    audit_service.record_event(
        db,
        "farm_boundary_created",
        actor_user_id=actor.id,
        ip_address=ip_address,
        metadata={"farm_name": farm_name, "revision": 1},
    )
    db.commit()
    db.refresh(fb)
    try:
        publish_location_event(
            {
                "type": "boundary.updated",
                "farm_id": fb.id,
                "revision": fb.revision,
                "status": fb.status,
            },
            farm_owner_user_id=fb.user_id,
            farm_id=fb.id,
        )
    except Exception as exc:
        logger.debug("boundary_event_publish_failed: %s", exc)
    return fb


def verify_farm_boundary(
    db: Session,
    *,
    actor: User,
    current_password: str,
    ip_address: str | None = None,
) -> FarmBoundary:
    robot_service.require_admin_with_reauth(actor, current_password)
    fb = _accessible_farm_boundary(db, actor)
    if fb is None:
        raise AppError(404, "not_found")
    fb.status = "verified"
    fb.verified_at = utcnow()
    fb.verified_by_user_id = actor.id
    audit_service.record_event(
        db,
        "farm_boundary_verified",
        actor_user_id=actor.id,
        ip_address=ip_address,
        metadata={"farm_boundary_id": fb.id},
    )
    db.commit()
    db.refresh(fb)
    try:
        publish_location_event(
            {
                "type": "boundary.updated",
                "farm_id": fb.id,
                "revision": fb.revision,
                "status": fb.status,
            },
            farm_owner_user_id=fb.user_id,
            farm_id=fb.id,
        )
    except Exception as exc:
        logger.debug("boundary_event_publish_failed: %s", exc)
    return fb


def get_farm_boundary_for_user(db: Session, actor: User) -> FarmBoundary | None:
    return _accessible_farm_boundary(db, actor)


def list_boundary_revisions(db: Session, actor: User) -> list[FarmBoundaryRevision]:
    fb = _accessible_farm_boundary(db, actor)
    if fb is None:
        return []
    return location_repo.list_boundary_revisions(db, fb.id)


def update_farm_boundary(
    db: Session,
    *,
    actor: User,
    payload: FarmBoundaryUpdateRequest,
    ip_address: str | None = None,
) -> FarmBoundary:
    fb = _accessible_farm_boundary(db, actor)
    if fb is None:
        raise AppError(404, "not_found")
    if payload.farm_name is None and payload.utara_number is None and payload.boundary is None:
        raise validation_error("body", "At least one of farm_name, utara_number or boundary is required")
    if payload.farm_name is not None:
        farm_name = payload.farm_name.strip()
        if not farm_name:
            raise validation_error("farm_name", "Farm name must not be blank")
        fb.farm_name = farm_name
    if payload.utara_number is not None:
        fb.utara_number = payload.utara_number.strip() or None
    geometry_changed = payload.boundary is not None
    if geometry_changed:
        points = _to_points(payload.boundary)
        validate_polygon(points)
        _ensure_zones_within_boundary(db, fb.id, points)
        area = calculate_area_sqm(points)
        reason = (
            payload.change_reason.strip()
            if payload.change_reason and payload.change_reason.strip()
            else "boundary updated"
        )
        rev = FarmBoundaryRevision(
            farm_boundary_id=fb.id,
            revision=fb.revision,
            boundary_json=fb.boundary_json,
            area_sqm=fb.area_sqm,
            area_acres=fb.area_acres,
            status=fb.status,
            changed_by_user_id=actor.id,
            change_reason=reason,
        )
        location_repo.add_boundary_revision(db, rev)
        fb.boundary_json = _points_to_json(points)
        fb.area_sqm = area
        fb.area_acres = area / SQM_PER_ACRE
        fb.status = "draft"
        fb.verified_at = None
        fb.verified_by_user_id = None
        fb.revision = fb.revision + 1
    audit_service.record_event(
        db,
        "farm_boundary_updated",
        actor_user_id=actor.id,
        ip_address=ip_address,
        metadata={
            "farm_name": fb.farm_name,
            "revision": fb.revision,
            "geometry_changed": geometry_changed,
        },
    )
    db.commit()
    db.refresh(fb)
    try:
        publish_location_event(
            {
                "type": "boundary.updated",
                "farm_id": fb.id,
                "revision": fb.revision,
                "status": fb.status,
            },
            farm_owner_user_id=fb.user_id,
            farm_id=fb.id,
        )
    except Exception as exc:
        logger.debug("boundary_event_publish_failed: %s", exc)
    return fb


def delete_farm_boundary(
    db: Session,
    *,
    actor: User,
    ip_address: str | None = None,
) -> int:
    """Delete the caller's farm boundary.

    Existing DB foreign keys delete zones and revisions (CASCADE) and keep
    sensor rows with their farm/zone links set to NULL (SET NULL).
    """
    fb = _accessible_farm_boundary(db, actor)
    if fb is None:
        raise AppError(404, "not_found")
    boundary_id = fb.id
    owner_id = fb.user_id
    audit_service.record_event(
        db,
        "farm_boundary_deleted",
        actor_user_id=actor.id,
        ip_address=ip_address,
        metadata={"farm_boundary_id": boundary_id, "farm_name": fb.farm_name},
    )
    db.delete(fb)
    db.commit()
    try:
        publish_location_event(
            {"type": "boundary.deleted", "farm_id": boundary_id},
            farm_owner_user_id=owner_id,
            farm_id=boundary_id,
        )
    except Exception as exc:
        logger.debug("boundary_event_publish_failed: %s", exc)
    return boundary_id


def _point_in_polygon(pt: tuple[float, float], poly: list[tuple[float, float]]) -> bool:
    ring = _normalize_ring(poly)
    x, y = pt[1], pt[0]
    n = len(ring)
    # Point on polygon edge counts as inside.
    for i in range(n):
        j = (i + 1) % n
        xi, yi = ring[i][1], ring[i][0]
        xj, yj = ring[j][1], ring[j][0]
        if (
            min(xi, xj) - _EPSILON <= x <= max(xi, xj) + _EPSILON
            and min(yi, yj) - _EPSILON <= y <= max(yi, yj) + _EPSILON
        ):
            cross = (x - xi) * (yj - yi) - (y - yi) * (xj - xi)
            if abs(cross) < 1e-9:
                return True
    inside = False
    j = n - 1
    for i in range(n):
        xi, yi = ring[i][1], ring[i][0]
        xj, yj = ring[j][1], ring[j][0]
        if ((yi > y) != (yj > y)) and (x < (xj - xi) * (y - yi) / (yj - yi) + xi):
            inside = not inside
        j = i
    return inside


def _proper_segments_intersect(
    a: tuple[float, float],
    b: tuple[float, float],
    c: tuple[float, float],
    d: tuple[float, float],
) -> bool:
    """True only when two segments cross strictly inside both segments.

    Touching at a vertex or sharing a boundary edge is allowed so a zone may
    touch the farm boundary without being rejected as outside.
    """
    def cross(o: tuple[float, float], p: tuple[float, float], q: tuple[float, float]) -> float:
        return (p[0] - o[0]) * (q[1] - o[1]) - (p[1] - o[1]) * (q[0] - o[0])

    d1 = cross(c, d, a)
    d2 = cross(c, d, b)
    d3 = cross(a, b, c)
    d4 = cross(a, b, d)
    return (
        ((d1 > _EPSILON and d2 < -_EPSILON) or (d1 < -_EPSILON and d2 > _EPSILON))
        and ((d3 > _EPSILON and d4 < -_EPSILON) or (d3 < -_EPSILON and d4 > _EPSILON))
    )


def _polygon_within(
    inner: list[tuple[float, float]], outer: list[tuple[float, float]]
) -> bool:
    inner_ring = _normalize_ring(inner)
    outer_ring = _normalize_ring(outer)
    if len(inner_ring) < 3 or len(outer_ring) < 3:
        return False
    if not all(_point_in_polygon(pt, outer_ring) for pt in inner_ring):
        return False
    # A vertex-only check can pass when an edge cuts across a concave notch.
    ni, no = len(inner_ring), len(outer_ring)
    for i in range(ni):
        a = inner_ring[i]
        b = inner_ring[(i + 1) % ni]
        for j in range(no):
            c = outer_ring[j]
            d = outer_ring[(j + 1) % no]
            if _proper_segments_intersect(a, b, c, d):
                return False
    return True


def _active_zones(db: Session, fb_id: int) -> list[FarmZone]:
    return [z for z in location_repo.list_zones(db, fb_id) if z.status == "active"]


def _ensure_zones_within_boundary(
    db: Session, fb_id: int, new_points: list[tuple[float, float]]
) -> None:
    """Reject a boundary change that would leave active zones outside the farm."""
    for zone in _active_zones(db, fb_id):
        zone_points = _json_to_points(zone.boundary_json)
        if not _polygon_within(zone_points, new_points):
            raise AppError(409, "zones_outside_new_boundary")


def create_farm_zone(
    db: Session,
    *,
    actor: User,
    payload: FarmZoneCreateRequest,
    ip_address: str | None = None,
) -> FarmZone:
    name = payload.name.strip()
    if not name:
        raise validation_error("name", "Zone name must not be blank")
    fb = _accessible_farm_boundary(db, actor)
    if fb is None:
        raise AppError(409, "farm_boundary_required")
    points = _to_points(payload.boundary)
    validate_polygon(points)
    farm_pts = _json_to_points(fb.boundary_json)
    if not _polygon_within(points, farm_pts):
        raise AppError(422, "zone_outside_farm")
    area = calculate_area_sqm(points)
    zone = FarmZone(
        farm_boundary_id=fb.id,
        name=name,
        zone_type=payload.zone_type.strip() if payload.zone_type else None,
        crop=payload.crop.strip() if payload.crop else None,
        boundary_json=_points_to_json(points),
        area_sqm=area,
        area_acres=area / SQM_PER_ACRE,
        status="active",
    )
    try:
        location_repo.add_zone(db, zone)
        audit_service.record_event(
            db,
            "farm_zone_created",
            actor_user_id=actor.id,
            ip_address=ip_address,
            metadata={"zone": name, "farm_boundary_id": fb.id},
        )
        db.commit()
    except IntegrityError:
        db.rollback()
        raise AppError(409, "zone_name_conflict") from None
    db.refresh(zone)
    try:
        publish_location_event(
            {
                "type": "zone.updated",
                "farm_id": fb.id,
                "zone_id": zone.id,
                "status": zone.status,
            },
            farm_owner_user_id=fb.user_id,
            farm_id=fb.id,
        )
    except Exception as exc:
        logger.debug("zone_event_publish_failed: %s", exc)
    return zone


def list_farm_zones(db: Session, actor: User) -> list[FarmZone]:
    fb = _accessible_farm_boundary(db, actor)
    if fb is None:
        return []
    return location_repo.list_zones(db, fb.id)


def update_farm_zone(
    db: Session,
    *,
    actor: User,
    zone_id: int,
    payload: FarmZoneUpdateRequest,
    ip_address: str | None = None,
) -> FarmZone:
    zone = location_repo.get_zone(db, zone_id)
    if zone is None:
        raise AppError(404, "not_found")
    fb = location_repo.get_farm_boundary(db, zone.farm_boundary_id)
    if fb is None or fb.user_id != actor.id:
        raise AppError(404, "not_found")
    if payload.name is not None:
        name = payload.name.strip()
        if not name:
            raise validation_error("name", "Zone name must not be blank")
        zone.name = name
    if payload.zone_type is not None:
        zone.zone_type = payload.zone_type.strip() or None
    if payload.crop is not None:
        zone.crop = payload.crop.strip() or None
    if payload.status is not None:
        zone.status = payload.status
    if payload.boundary is not None:
        points = _to_points(payload.boundary)
        validate_polygon(points)
        farm_points = _json_to_points(fb.boundary_json)
        if not _polygon_within(points, farm_points):
            raise AppError(422, "zone_outside_farm")
        area = calculate_area_sqm(points)
        zone.boundary_json = _points_to_json(points)
        zone.area_sqm = area
        zone.area_acres = area / SQM_PER_ACRE
    try:
        audit_service.record_event(
            db,
            "farm_zone_updated",
            actor_user_id=actor.id,
            ip_address=ip_address,
            metadata={"zone_id": zone_id},
        )
        db.commit()
    except IntegrityError:
        db.rollback()
        raise AppError(409, "zone_name_conflict") from None
    db.refresh(zone)
    try:
        publish_location_event(
            {
                "type": "zone.updated",
                "farm_id": fb.id,
                "zone_id": zone.id,
                "status": zone.status,
            },
            farm_owner_user_id=fb.user_id,
            farm_id=fb.id,
        )
    except Exception as exc:
        logger.debug("zone_event_publish_failed: %s", exc)
    return zone


def deactivate_farm_zone(
    db: Session,
    *,
    actor: User,
    zone_id: int,
    ip_address: str | None = None,
) -> FarmZone:
    zone = location_repo.get_zone(db, zone_id)
    if zone is None:
        raise AppError(404, "not_found")
    fb = location_repo.get_farm_boundary(db, zone.farm_boundary_id)
    if fb is None or fb.user_id != actor.id:
        raise AppError(404, "not_found")
    zone.status = "inactive"
    audit_service.record_event(
        db,
        "farm_zone_deactivated",
        actor_user_id=actor.id,
        ip_address=ip_address,
        metadata={"zone_id": zone_id},
    )
    db.commit()
    db.refresh(zone)
    try:
        publish_location_event(
            {
                "type": "zone.updated",
                "farm_id": fb.id,
                "zone_id": zone.id,
                "status": zone.status,
            },
            farm_owner_user_id=fb.user_id,
            farm_id=fb.id,
        )
    except Exception as exc:
        logger.debug("zone_event_publish_failed: %s", exc)
    return zone


# ---- Robot GPS ----


def freshness_for_location(
    rl: RobotLocation | None,
    now: datetime,
    stale_seconds: int | None = None,
) -> tuple[int | None, str]:
    if rl is None:
        return None, "no_data"
    threshold = (
        stale_seconds
        if stale_seconds is not None
        else get_settings().location_stale_timeout_seconds
    )
    received = ensure_utc(rl.received_at)
    if received is None:
        return None, "no_data"
    age = max(0, int((now - received).total_seconds()))
    if age <= threshold:
        return age, "fresh"
    return age, "stale"


def ingest_robot_location(
    db: Session,
    *,
    device_id: str,
    header_device_id: str | None,
    device_secret: str | None,
    payload: RobotLocationIngestRequest,
    source_ip: str | None = None,
) -> tuple[RobotLocation, Robot]:
    settings = get_settings()
    enforce_device_auth_rate_limit(source_ip)
    enforce_location_ingest_rate_limit(device_id, source_ip)
    now = utcnow()
    device, credential = movement_service._authenticate_device(
        db,
        path_device_id=device_id,
        header_device_id=header_device_id,
        device_secret=device_secret,
        source_ip=source_ip,
    )
    if payload.schema_version != "1":
        raise validation_error("schema_version", "Unsupported schema version")
    if payload.fix_quality == "none":
        raise AppError(422, "no_gps_fix")
    recorded_at = ensure_utc(payload.ts)
    if recorded_at is None:
        raise validation_error("ts", "Timestamp is required")
    if abs((now - recorded_at).total_seconds()) > settings.heartbeat_max_clock_skew_seconds:
        raise validation_error("ts", "Device timestamp is outside the allowed clock skew")
    assoc = device_repo.get_active_association_for_device(db, device.id)
    if assoc is None:
        raise AppError(409, "device_not_associated")
    robot = robot_repo.get_robot(db, assoc.robot_id)
    if robot is None:
        raise AppError(409, "device_not_associated")
    if location_repo.location_id_exists(db, payload.msg_id, device.id):
        audit_service.record_event(
            db,
            "robot_location_replayed",
            ip_address=source_ip,
            metadata={"device_id": device.device_id, "msg_id": payload.msg_id},
        )
        db.commit()
        raise AppError(409, "replay_detected")
    latest = location_repo.get_latest_robot_location(db, robot.id)
    if latest is not None:
        latest_ts = ensure_utc(latest.device_timestamp)
        if latest_ts is not None and recorded_at < latest_ts:
            audit_service.record_event(
                db,
                "robot_location_out_of_order",
                ip_address=source_ip,
                metadata={
                    "robot_uid": robot.robot_uid,
                    "device_id": device.device_id,
                    "msg_id": payload.msg_id,
                },
            )
            db.commit()
            raise AppError(409, "out_of_order_timestamp")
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
    try:
        location_repo.add_robot_location(db, rl)
        device.last_seen_at = now
        if source_ip:
            device.last_ip = source_ip[:64]
        credential.last_used_at = now
        audit_service.record_event(
            db,
            "robot_location_ingested",
            ip_address=source_ip,
            metadata={
                "robot_uid": robot.robot_uid,
                "device_id": device.device_id,
                "msg_id": payload.msg_id,
            },
        )
        db.commit()
    except IntegrityError:
        db.rollback()
        audit_service.record_event(
            db,
            "robot_location_replayed",
            ip_address=source_ip,
            metadata={"device_id": device.device_id, "msg_id": payload.msg_id},
        )
        db.commit()
        raise AppError(409, "replay_detected") from None
    db.refresh(rl)
    try:
        position = location_repo.get_sensor_position(db, device.id)
        position_farm = (
            location_repo.get_farm_boundary(db, position.farm_boundary_id)
            if position is not None and position.farm_boundary_id is not None
            else None
        )
        publish_location_event(
            {
                "type": "location.updated",
                "robot_uid": robot.robot_uid,
                "device_id": device.device_id,
                "latitude": rl.latitude,
                "longitude": rl.longitude,
                "accuracy_meters": rl.accuracy_meters,
                "received_at": ensure_utc(rl.received_at).isoformat(),
                "device_timestamp": ensure_utc(rl.device_timestamp).isoformat(),
                "freshness": "fresh",
            },
            robot_id=robot.id,
            farm_owner_user_id=position_farm.user_id if position_farm is not None else None,
            farm_id=position_farm.id if position_farm is not None else None,
        )
    except Exception as exc:
        logger.debug("location_event_publish_failed: %s", exc)
    return rl, robot


def get_latest_robot_location(
    db: Session, *, actor: User, robot_uid: str
) -> tuple[RobotLocation | None, Robot, int | None, str]:
    robot = robot_repo.get_robot_by_uid(db, robot_uid)
    if robot is None:
        raise AppError(404, "not_found")
    allowed = robot_service.accessible_robot_ids(db, actor)
    if allowed is not None and robot.id not in allowed:
        raise AppError(404, "not_found")
    rl = location_repo.get_latest_robot_location(db, robot.id)
    age, status = freshness_for_location(rl, utcnow())
    return rl, robot, age, status


def list_robot_location_history(
    db: Session,
    *,
    actor: User,
    robot_uid: str,
    limit: int,
    offset: int,
    since: datetime | None = None,
    until: datetime | None = None,
) -> tuple[list[RobotLocation], int, Robot]:
    robot = robot_repo.get_robot_by_uid(db, robot_uid)
    if robot is None:
        raise AppError(404, "not_found")
    allowed = robot_service.accessible_robot_ids(db, actor)
    if allowed is not None and robot.id not in allowed:
        raise AppError(404, "not_found")
    since_utc = ensure_utc(since)
    until_utc = ensure_utc(until)
    if since_utc is not None and until_utc is not None and since_utc > until_utc:
        raise validation_error("since", "Start timestamp must be before end timestamp")
    items, total = location_repo.list_robot_locations(
        db,
        robot.id,
        limit=limit,
        offset=offset,
        since=since_utc,
        until=until_utc,
    )
    return items, total, robot


# ---- Sensor positions ----


def upsert_sensor_position(
    db: Session,
    *,
    actor: User,
    device_id: str,
    payload: SensorPositionUpsertRequest,
    ip_address: str | None = None,
) -> SensorPosition:
    device = device_repo.get_device_by_public_id(db, device_id)
    if device is None:
        raise AppError(404, "not_found")
    device_service.ensure_device_access(db, actor, device)
    fb = _accessible_farm_boundary(db, actor)
    farm_boundary_id = fb.id if fb is not None else None
    farm_zone_id = None
    if payload.farm_zone_id is not None:
        if fb is None:
            raise AppError(404, "not_found")
        zone = location_repo.get_zone(db, payload.farm_zone_id)
        if zone is None or zone.farm_boundary_id != fb.id:
            raise AppError(404, "not_found")
        farm_zone_id = zone.id
    verified_at = None
    verified_by = None
    if payload.verify:
        robot_service.require_admin_with_reauth(actor, payload.current_password)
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
    audit_service.record_event(
        db,
        "sensor_position_upserted",
        actor_user_id=actor.id,
        ip_address=ip_address,
        metadata={"device_id": device_id, "verified": payload.verify},
    )
    db.commit()
    db.refresh(result)
    try:
        assoc = device_repo.get_active_association_for_device(db, device.id)
        publish_location_event(
            {
                "type": "sensor_position.updated",
                "device_id": device_id,
                "farm_id": result.farm_boundary_id,
                "farm_zone_id": result.farm_zone_id,
                "latitude": result.latitude,
                "longitude": result.longitude,
            },
            robot_id=assoc.robot_id if assoc is not None else None,
            farm_owner_user_id=fb.user_id if fb is not None else actor.id,
            farm_id=result.farm_boundary_id,
        )
    except Exception as exc:
        logger.debug("sensor_position_event_publish_failed: %s", exc)
    return result


def list_sensor_positions(db: Session, actor: User) -> list[SensorPosition]:
    fb = _accessible_farm_boundary(db, actor)
    if fb is None:
        return []
    return location_repo.list_sensor_positions_by_farm(db, fb.id)


# ---- M03 integration ----


def get_location_overview_data(db: Session, *, actor: User):
    now = utcnow()
    fb = _accessible_farm_boundary(db, actor)
    zones = location_repo.list_zones(db, fb.id) if fb is not None else []
    sensor_positions = (
        location_repo.list_sensor_positions_by_farm(db, fb.id)
        if fb is not None
        else []
    )
    allowed_ids = robot_service.accessible_robot_ids(db, actor)
    if allowed_ids is None:
        robots = list(db.scalars(select(Robot).order_by(Robot.id)).all())
    else:
        robots = [
            r
            for rid in sorted(allowed_ids)
            if (r := robot_repo.get_robot(db, rid)) is not None
        ]
    robot_locs: list[tuple[Robot, RobotLocation, int | None, str]] = []
    last_update: datetime | None = None
    for r in robots:
        rl = location_repo.get_latest_robot_location(db, r.id)
        if rl is not None:
            age, status = freshness_for_location(rl, now)
            robot_locs.append((r, rl, age, status))
            received = ensure_utc(rl.received_at)
            if received is not None and (last_update is None or received > last_update):
                last_update = received
    robot_locs.sort(
        key=lambda item: (
            ensure_utc(item[1].received_at) or datetime.min.replace(tzinfo=timezone.utc),
            item[1].id,
        ),
        reverse=True,
    )
    return fb, zones, sensor_positions, robot_locs, last_update


# ---- Location state ----


def _robot_online(
    devices: list, now: datetime, timeout_seconds: int
) -> bool | None:
    if not devices:
        return None
    for device in devices:
        if device.status != "active" or device.last_seen_at is None:
            continue
        seen = ensure_utc(device.last_seen_at)
        if seen is not None and (now - seen).total_seconds() <= timeout_seconds:
            return True
    return False


def location_status_for(
    *,
    online: bool | None,
    rl: RobotLocation | None,
    freshness: str,
) -> str:
    """Return a clear robot location state.

    States: ``online`` (online device with a fresh GPS fix), ``stale`` (online
    device, last fix older than the freshness threshold), ``no_fix`` (online
    device without a valid fix yet), ``offline`` (no active device heartbeat),
    ``unknown`` (no associated device). Invalid telemetry is rejected at
    ingestion and never stored.
    """
    if online is None:
        return "unknown"
    if not online:
        return "offline"
    if rl is None or rl.fix_quality == "none":
        return "no_fix"
    if freshness == "fresh":
        return "online"
    if freshness == "stale":
        return "stale"
    return "unknown"


def list_robot_location_states(
    db: Session, *, actor: User, now: datetime | None = None
) -> list[tuple[Robot, RobotLocation | None, int | None, str, bool | None, str]]:
    """Return every accessible robot with its latest location and status.

    Ordered by latest received GPS time (newest first); robots without any
    location come last in robot ID order.
    """
    now = now or utcnow()
    allowed = robot_service.accessible_robot_ids(db, actor)
    if allowed is None:
        robots = list(db.scalars(select(Robot).order_by(Robot.id)).all())
    elif allowed:
        robots = list(
            db.scalars(select(Robot).where(Robot.id.in_(sorted(allowed))).order_by(Robot.id)).all()
        )
    else:
        robots = []
    settings = get_settings()
    device_map = dashboard_repo.active_devices_by_robot(db, [r.id for r in robots])
    states: list[tuple[Robot, RobotLocation | None, int | None, str, bool | None, str]] = []
    for robot in robots:
        rl = location_repo.get_latest_robot_location(db, robot.id)
        age, freshness = freshness_for_location(rl, now)
        online = _robot_online(
            device_map.get(robot.id, []), now, settings.heartbeat_timeout_seconds
        )
        status = location_status_for(online=online, rl=rl, freshness=freshness)
        states.append((robot, rl, age, freshness, online, status))

    def _sort_key(item):
        robot, rl, *_rest = item
        received = ensure_utc(rl.received_at) if rl is not None else None
        return (
            0 if rl is not None else 1,
            -(received.timestamp()) if received is not None else 0.0,
            robot.id,
        )

    states.sort(key=_sort_key)
    return states
