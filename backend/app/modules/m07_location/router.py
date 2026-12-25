"""M07 HTTP endpoints: GPS tracking and farm mapping."""

from __future__ import annotations

import asyncio
import json
from datetime import datetime

from fastapi import APIRouter, Depends, Query, Request
from sqlalchemy.orm import Session

from app.core.location_events import recent_events, latest_seq
from app.core.rate_limit import enforce_dashboard_rate_limit
from app.database.session import get_db
from app.permissions.dependencies import AuthContext, require_permission
from app.schemas.location import (
    FarmBoundaryCreateRequest,
    FarmBoundaryResponse,
    FarmBoundaryRevisionResponse,
    FarmBoundaryVerifyRequest,
    FarmMapResponse,
    FarmZoneCreateRequest,
    FarmZoneResponse,
    FarmZoneUpdateRequest,
    RobotLocationIngestRequest,
    RobotLocationResponse,
    SensorPositionResponse,
    SensorPositionUpsertRequest,
)
from app.services import location_service

router = APIRouter()


def dashboard_access(ctx: AuthContext = Depends(require_permission("dashboard:view"))):
    enforce_dashboard_rate_limit(ctx.user.id)
    return ctx




def _fb_to_response(fb):
    from app.schemas.location import CoordinatePoint
    pts = location_service._json_to_points(fb.boundary_json)
    return FarmBoundaryResponse(
        farm_boundary_id=fb.id,
        user_id=fb.user_id,
        farm_name=fb.farm_name,
        utara_number=fb.utara_number,
        boundary=[CoordinatePoint(latitude=p[0], longitude=p[1]) for p in pts],
        area_sqm=fb.area_sqm,
        area_acres=fb.area_acres,
        status=fb.status,
        revision=fb.revision,
        verified_at=fb.verified_at,
        created_at=fb.created_at,
        updated_at=fb.updated_at,
    )


def _zone_to_response(z):
    from app.schemas.location import CoordinatePoint
    pts = location_service._json_to_points(z.boundary_json)
    return FarmZoneResponse(
        zone_id=z.id,
        farm_boundary_id=z.farm_boundary_id,
        name=z.name,
        zone_type=z.zone_type,
        crop=z.crop,
        boundary=[CoordinatePoint(latitude=p[0], longitude=p[1]) for p in pts],
        area_sqm=z.area_sqm,
        area_acres=z.area_acres,
        status=z.status,
        created_at=z.created_at,
        updated_at=z.updated_at,
    )


def _rl_to_response(rl, robot_uid, device_public_id, now):
    age = int((now - location_service.ensure_utc(rl.received_at)).total_seconds()) if rl else None
    freshness = "fresh" if (age is not None and age <= 300) else ("stale" if age is not None else "no_data")
    return RobotLocationResponse(
        location_id=rl.id,
        robot_uid=robot_uid,
        device_id=device_public_id,
        latitude=rl.latitude,
        longitude=rl.longitude,
        accuracy_meters=rl.accuracy_meters,
        altitude_meters=rl.altitude_meters,
        speed_mps=rl.speed_mps,
        heading_degrees=rl.heading_degrees,
        fix_quality=rl.fix_quality,
        device_timestamp=rl.device_timestamp,
        received_at=rl.received_at,
        freshness=freshness,
        age_seconds=age,
    )


# Farm boundary
@router.post("/farms/boundary", response_model=FarmBoundaryResponse, status_code=201, tags=["M07 Location"])
def create_boundary(payload: FarmBoundaryCreateRequest, ctx: AuthContext = Depends(require_permission("dashboard:view")), db: Session = Depends(get_db)):
    fb = location_service.create_farm_boundary(db, actor=ctx.user, payload=payload)
    return _fb_to_response(fb)


@router.get("/farms/boundary", response_model=FarmBoundaryResponse, tags=["M07 Location"])
def get_boundary(ctx: AuthContext = Depends(require_permission("dashboard:view")), db: Session = Depends(get_db)):
    fb = location_service.get_farm_boundary_for_user(db, ctx.user)
    if fb is None:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail="not_found")
    return _fb_to_response(fb)


@router.get("/farms/boundary/revisions", response_model=list[FarmBoundaryRevisionResponse], tags=["M07 Location"])
def list_revisions(ctx: AuthContext = Depends(require_permission("dashboard:view")), db: Session = Depends(get_db)):
    revs = location_service.list_boundary_revisions(db, ctx.user)
    out = []
    for r in revs:
        pts = location_service._json_to_points(r.boundary_json)
        from app.schemas.location import CoordinatePoint
        out.append(FarmBoundaryRevisionResponse(
            revision=r.revision,
            status=r.status,
            area_sqm=r.area_sqm,
            area_acres=r.area_acres,
            boundary=[CoordinatePoint(latitude=p[0], longitude=p[1]) for p in pts],
            created_at=r.created_at,
        ))
    return out


@router.post("/farms/boundary/verify", response_model=FarmBoundaryResponse, tags=["M07 Location"])
def verify_boundary(payload: FarmBoundaryVerifyRequest, ctx: AuthContext = Depends(require_permission("settings:manage")), db: Session = Depends(get_db)):
    fb = location_service.verify_farm_boundary(db, actor=ctx.user, current_password=payload.current_password)
    return _fb_to_response(fb)


# Zones
@router.post("/farms/zones", response_model=FarmZoneResponse, status_code=201, tags=["M07 Location"])
def create_zone(payload: FarmZoneCreateRequest, ctx: AuthContext = Depends(require_permission("dashboard:view")), db: Session = Depends(get_db)):
    z = location_service.create_farm_zone(db, actor=ctx.user, payload=payload)
    return _zone_to_response(z)


@router.get("/farms/zones", response_model=list[FarmZoneResponse], tags=["M07 Location"])
def list_zones(ctx: AuthContext = Depends(require_permission("dashboard:view")), db: Session = Depends(get_db)):
    return [_zone_to_response(z) for z in location_service.list_farm_zones(db, ctx.user)]


@router.patch("/farms/zones/{zone_id}", response_model=FarmZoneResponse, tags=["M07 Location"])
def update_zone(zone_id: int, payload: FarmZoneUpdateRequest, ctx: AuthContext = Depends(require_permission("dashboard:view")), db: Session = Depends(get_db)):
    z = location_service.update_farm_zone(db, actor=ctx.user, zone_id=zone_id, payload=payload)
    return _zone_to_response(z)


@router.delete("/farms/zones/{zone_id}", response_model=FarmZoneResponse, tags=["M07 Location"])
def deactivate_zone(zone_id: int, ctx: AuthContext = Depends(require_permission("dashboard:view")), db: Session = Depends(get_db)):
    z = location_service.deactivate_farm_zone(db, actor=ctx.user, zone_id=zone_id)
    return _zone_to_response(z)


# Robot GPS
from fastapi import Header


@router.post("/devices/{device_id}/location", tags=["M07 Location"])
def ingest_location(
    device_id: str,
    payload: RobotLocationIngestRequest,
    x_device_id: str | None = Header(default=None, alias="X-Device-Id"),
    x_device_secret: str | None = Header(default=None, alias="X-Device-Secret"),
    db: Session = Depends(get_db),
):
    rl, robot = location_service.ingest_robot_location(
        db, device_id=device_id, header_device_id=x_device_id, device_secret=x_device_secret, payload=payload
    )
    from app.repositories.device_repo import get_device_by_public_id
    device = get_device_by_public_id(db, device_id)
    return {"accepted": True, "location_id": rl.id, "robot_uid": robot.robot_uid, "device_id": device.device_id}


@router.get("/robots/{robot_uid}/location", response_model=RobotLocationResponse, tags=["M07 Location"])
def latest_location(robot_uid: str, ctx: AuthContext = Depends(require_permission("dashboard:view")), db: Session = Depends(get_db)):
    rl, robot, age, status = location_service.get_latest_robot_location(db, actor=ctx.user, robot_uid=robot_uid)
    if rl is None:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail="no_location")
    device = db.get(__import__("app.models.device", fromlist=["Device"]).Device, rl.device_id)
    return _rl_to_response(rl, robot.robot_uid, device.device_id, __import__("datetime").datetime.now(__import__("datetime").timezone.utc))


@router.get("/robots/{robot_uid}/locations", tags=["M07 Location"])
def location_history(
    robot_uid: str,
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    ctx: AuthContext = Depends(require_permission("dashboard:view")),
    db: Session = Depends(get_db),
):
    items, total, robot = location_service.list_robot_location_history(db, actor=ctx.user, robot_uid=robot_uid, limit=limit, offset=offset)
    now = __import__("datetime").datetime.now(__import__("datetime").timezone.utc)
    out = []
    for rl in items:
        device = db.get(__import__("app.models.device", fromlist=["Device"]).Device, rl.device_id)
        out.append(_rl_to_response(rl, robot.robot_uid, device.device_id, now))
    return {"items": out, "total": total, "limit": limit, "offset": offset}


# Sensor positions
@router.put("/devices/{device_id}/position", response_model=SensorPositionResponse, tags=["M07 Location"])
def upsert_position(device_id: str, payload: SensorPositionUpsertRequest, ctx: AuthContext = Depends(require_permission("dashboard:view")), db: Session = Depends(get_db)):
    sp = location_service.upsert_sensor_position(db, actor=ctx.user, device_id=device_id, payload=payload)
    from app.repositories.device_repo import get_device_by_public_id
    device = get_device_by_public_id(db, device_id)
    return SensorPositionResponse(
        device_id=device.device_id,
        farm_boundary_id=sp.farm_boundary_id,
        farm_zone_id=sp.farm_zone_id,
        latitude=sp.latitude,
        longitude=sp.longitude,
        accuracy_meters=sp.accuracy_meters,
        status=sp.status,
        verified_at=sp.verified_at,
        created_at=sp.created_at,
        updated_at=sp.updated_at,
    )


@router.get("/farms/positions", response_model=list[SensorPositionResponse], tags=["M07 Location"])
def list_positions(ctx: AuthContext = Depends(require_permission("dashboard:view")), db: Session = Depends(get_db)):
    sps = location_service.list_sensor_positions(db, ctx.user)
    out = []
    for sp in sps:
        from app.repositories.device_repo import get_device_by_public_id
        # find device public id
        from app.models.device import Device
        dev = db.get(Device, sp.device_id)
        out.append(SensorPositionResponse(
            device_id=dev.device_id,
            farm_boundary_id=sp.farm_boundary_id,
            farm_zone_id=sp.farm_zone_id,
            latitude=sp.latitude,
            longitude=sp.longitude,
            accuracy_meters=sp.accuracy_meters,
            status=sp.status,
            verified_at=sp.verified_at,
            created_at=sp.created_at,
            updated_at=sp.updated_at,
        ))
    return out


# Farm map
@router.get("/farms/map", response_model=FarmMapResponse, tags=["M07 Location"])
def farm_map(ctx: AuthContext = Depends(require_permission("dashboard:view")), db: Session = Depends(get_db)):
    from app.schemas.location import FarmMapResponse, FarmBoundaryResponse, FarmZoneResponse, SensorPositionResponse, RobotLocationResponse, CoordinatePoint
    from datetime import datetime, timezone
    fb, zones, sps, robot_locs, last_update = location_service.get_location_overview_data(db, actor=ctx.user)
    fb_resp = _fb_to_response(fb) if fb is not None else None
    zone_resps = [_zone_to_response(z) for z in zones]
    sp_resps = []
    for sp in sps:
        dev = db.get(__import__("app.models.device", fromlist=["Device"]).Device, sp.device_id)
        sp_resps.append(SensorPositionResponse(
            device_id=dev.device_id,
            farm_boundary_id=sp.farm_boundary_id,
            farm_zone_id=sp.farm_zone_id,
            latitude=sp.latitude,
            longitude=sp.longitude,
            accuracy_meters=sp.accuracy_meters,
            status=sp.status,
            verified_at=sp.verified_at,
            created_at=sp.created_at,
            updated_at=sp.updated_at,
        ))
    now = datetime.now(timezone.utc)
    latest_rl_resp = None
    if robot_locs:
        r, rl, age, status = robot_locs[0]
        dev = db.get(__import__("app.models.device", fromlist=["Device"]).Device, rl.device_id)
        latest_rl_resp = _rl_to_response(rl, r.robot_uid, dev.device_id, now)
    return FarmMapResponse(
        generated_at=now,
        farm_boundary=fb_resp,
        zones=zone_resps,
        sensor_positions=sp_resps,
        latest_robot_location=latest_rl_resp,
        robot_locations_count=sum(1 for _ in robot_locs),
    )

from fastapi.responses import StreamingResponse


@router.get("/farms/location/stream", tags=["M07 Location"])
async def location_stream(ctx: AuthContext = Depends(require_permission("dashboard:view"))):
    """Interim SSE transport for location updates (M12 MQTT pending)."""
    from app.core.location_events import recent_events, latest_seq

    async def gen():
        last_seq = latest_seq()
        while True:
            for ev in recent_events(since_seq=last_seq):
                yield f"data: {json.dumps(ev)}\n\n"
                last_seq = ev["seq"]
            await asyncio.sleep(2)
            last_seq = latest_seq()

    return StreamingResponse(gen(), media_type="text/event-stream")
