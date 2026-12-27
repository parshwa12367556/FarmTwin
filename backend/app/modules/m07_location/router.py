"""M07 HTTP endpoints: GPS tracking and farm mapping."""

from __future__ import annotations

import asyncio
import json
from datetime import datetime

from fastapi import APIRouter, Depends, Header, HTTPException, Path, Query, Request
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.core.cookies import client_ip_from_request
from app.core.location_events import latest_seq, recent_events_since
from app.core.rate_limit import enforce_location_read_rate_limit
from app.database.base import ensure_utc, utcnow
from app.database.session import get_db
from app.permissions.dependencies import AuthContext, require_permission
from app.repositories import device_repo
from app.schemas.location import (
    CoordinatePoint,
    FarmBoundaryCreateRequest,
    FarmBoundaryResponse,
    FarmBoundaryRevisionResponse,
    FarmBoundaryUpdateRequest,
    FarmBoundaryVerifyRequest,
    FarmMapResponse,
    FarmZoneCreateRequest,
    FarmZoneResponse,
    FarmZoneUpdateRequest,
    RobotLocationIngestRequest,
    RobotLocationResponse,
    RobotMapState,
    SensorPositionResponse,
    SensorPositionUpsertRequest,
)
from app.services import location_service, robot_service

router = APIRouter()


def location_access(
    ctx: AuthContext = Depends(require_permission("dashboard:view")),
) -> AuthContext:
    """Enforce M01 dashboard:view permission and M07 per-user rate limit."""
    enforce_location_read_rate_limit(ctx.user.id)
    return ctx


def location_history_access(
    ctx: AuthContext = Depends(require_permission("history:view")),
) -> AuthContext:
    """Enforce M01 history:view permission and M07 per-user rate limit."""
    enforce_location_read_rate_limit(ctx.user.id)
    return ctx


def location_mutation_access(
    ctx: AuthContext = Depends(require_permission("locations:manage")),
) -> AuthContext:
    """Require M07 location management permission for field configuration mutations."""
    enforce_location_read_rate_limit(ctx.user.id)
    return ctx


def _fb_to_response(fb) -> FarmBoundaryResponse:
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
        verified_at=ensure_utc(fb.verified_at),
        created_at=ensure_utc(fb.created_at),
        updated_at=ensure_utc(fb.updated_at),
    )


def _zone_to_response(z) -> FarmZoneResponse:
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
        created_at=ensure_utc(z.created_at),
        updated_at=ensure_utc(z.updated_at),
    )


def _rl_to_response(
    rl,
    robot_uid: str,
    device_public_id: str,
    now: datetime,
    *,
    robot_online: bool | None = None,
    location_status: str | None = None,
) -> RobotLocationResponse:
    age, freshness = location_service.freshness_for_location(rl, now)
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
        device_timestamp=ensure_utc(rl.device_timestamp),
        received_at=ensure_utc(rl.received_at),
        freshness=freshness,
        age_seconds=age,
        robot_online=robot_online,
        location_status=location_status,
    )


def _sp_to_response(sp, device_public_id: str) -> SensorPositionResponse:
    return SensorPositionResponse(
        device_id=device_public_id,
        farm_boundary_id=sp.farm_boundary_id,
        farm_zone_id=sp.farm_zone_id,
        latitude=sp.latitude,
        longitude=sp.longitude,
        accuracy_meters=sp.accuracy_meters,
        status=sp.status,
        verified_at=ensure_utc(sp.verified_at),
        created_at=ensure_utc(sp.created_at),
        updated_at=ensure_utc(sp.updated_at),
    )


# Farm boundary
@router.post(
    "/farms/boundary",
    response_model=FarmBoundaryResponse,
    status_code=201,
    tags=["M07 Location"],
)
def create_boundary(
    payload: FarmBoundaryCreateRequest,
    request: Request,
    ctx: AuthContext = Depends(location_mutation_access),
    db: Session = Depends(get_db),
):
    fb = location_service.create_farm_boundary(
        db,
        actor=ctx.user,
        payload=payload,
        ip_address=client_ip_from_request(request),
    )
    return _fb_to_response(fb)


@router.get(
    "/farms/boundary",
    response_model=FarmBoundaryResponse,
    tags=["M07 Location"],
)
def get_boundary(
    ctx: AuthContext = Depends(location_access),
    db: Session = Depends(get_db),
):
    fb = location_service.get_farm_boundary_for_user(db, ctx.user)
    if fb is None:
        raise HTTPException(status_code=404, detail="not_found")
    return _fb_to_response(fb)


@router.patch(
    "/farms/boundary",
    response_model=FarmBoundaryResponse,
    tags=["M07 Location"],
)
def update_boundary(
    payload: FarmBoundaryUpdateRequest,
    request: Request,
    ctx: AuthContext = Depends(location_mutation_access),
    db: Session = Depends(get_db),
):
    fb = location_service.update_farm_boundary(
        db,
        actor=ctx.user,
        payload=payload,
        ip_address=client_ip_from_request(request),
    )
    return _fb_to_response(fb)


@router.delete(
    "/farms/boundary",
    tags=["M07 Location"],
)
def remove_boundary(
    request: Request,
    ctx: AuthContext = Depends(location_mutation_access),
    db: Session = Depends(get_db),
):
    boundary_id = location_service.delete_farm_boundary(
        db,
        actor=ctx.user,
        ip_address=client_ip_from_request(request),
    )
    return {"deleted": True, "farm_boundary_id": boundary_id}


@router.get(
    "/farms/boundary/revisions",
    response_model=list[FarmBoundaryRevisionResponse],
    tags=["M07 Location"],
)
def list_revisions(
    ctx: AuthContext = Depends(location_access),
    db: Session = Depends(get_db),
):
    revs = location_service.list_boundary_revisions(db, ctx.user)
    out: list[FarmBoundaryRevisionResponse] = []
    for r in revs:
        pts = location_service._json_to_points(r.boundary_json)
        out.append(
            FarmBoundaryRevisionResponse(
                revision=r.revision,
                status=r.status,
                area_sqm=r.area_sqm,
                area_acres=r.area_acres,
                boundary=[CoordinatePoint(latitude=p[0], longitude=p[1]) for p in pts],
                created_at=ensure_utc(r.created_at),
            )
        )
    return out


@router.post(
    "/farms/boundary/verify",
    response_model=FarmBoundaryResponse,
    tags=["M07 Location"],
)
def verify_boundary(
    payload: FarmBoundaryVerifyRequest,
    request: Request,
    ctx: AuthContext = Depends(require_permission("settings:manage")),
    db: Session = Depends(get_db),
):
    enforce_location_read_rate_limit(ctx.user.id)
    fb = location_service.verify_farm_boundary(
        db,
        actor=ctx.user,
        current_password=payload.current_password,
        ip_address=client_ip_from_request(request),
    )
    return _fb_to_response(fb)


# Zones
@router.post(
    "/farms/zones",
    response_model=FarmZoneResponse,
    status_code=201,
    tags=["M07 Location"],
)
def create_zone(
    payload: FarmZoneCreateRequest,
    request: Request,
    ctx: AuthContext = Depends(location_mutation_access),
    db: Session = Depends(get_db),
):
    z = location_service.create_farm_zone(
        db,
        actor=ctx.user,
        payload=payload,
        ip_address=client_ip_from_request(request),
    )
    return _zone_to_response(z)


@router.get(
    "/farms/zones",
    response_model=list[FarmZoneResponse],
    tags=["M07 Location"],
)
def list_zones(
    ctx: AuthContext = Depends(location_access),
    db: Session = Depends(get_db),
):
    return [_zone_to_response(z) for z in location_service.list_farm_zones(db, ctx.user)]


@router.patch(
    "/farms/zones/{zone_id}",
    response_model=FarmZoneResponse,
    tags=["M07 Location"],
)
def update_zone(
    zone_id: int,
    payload: FarmZoneUpdateRequest,
    request: Request,
    ctx: AuthContext = Depends(location_mutation_access),
    db: Session = Depends(get_db),
):
    z = location_service.update_farm_zone(
        db,
        actor=ctx.user,
        zone_id=zone_id,
        payload=payload,
        ip_address=client_ip_from_request(request),
    )
    return _zone_to_response(z)


@router.delete(
    "/farms/zones/{zone_id}",
    response_model=FarmZoneResponse,
    tags=["M07 Location"],
)
def deactivate_zone(
    zone_id: int,
    request: Request,
    ctx: AuthContext = Depends(location_mutation_access),
    db: Session = Depends(get_db),
):
    z = location_service.deactivate_farm_zone(
        db,
        actor=ctx.user,
        zone_id=zone_id,
        ip_address=client_ip_from_request(request),
    )
    return _zone_to_response(z)


# Robot GPS
@router.post("/devices/{device_id}/location", tags=["M07 Location"])
def ingest_location(
    payload: RobotLocationIngestRequest,
    request: Request,
    device_id: str = Path(min_length=1, max_length=32),
    x_device_id: str | None = Header(default=None, alias="X-Device-Id"),
    x_device_secret: str | None = Header(default=None, alias="X-Device-Secret"),
    db: Session = Depends(get_db),
):
    rl, robot = location_service.ingest_robot_location(
        db,
        device_id=device_id,
        header_device_id=x_device_id,
        device_secret=x_device_secret,
        payload=payload,
        source_ip=client_ip_from_request(request),
    )
    device = device_repo.get_device(db, rl.device_id)
    return {
        "accepted": True,
        "location_id": rl.id,
        "robot_uid": robot.robot_uid,
        "device_id": device.device_id if device is not None else device_id,
    }


@router.get(
    "/robots/{robot_uid}/location",
    response_model=RobotLocationResponse,
    tags=["M07 Location"],
)
def latest_location(
    robot_uid: str = Path(min_length=1, max_length=32),
    ctx: AuthContext = Depends(location_access),
    db: Session = Depends(get_db),
):
    rl, robot, _age, _status = location_service.get_latest_robot_location(
        db, actor=ctx.user, robot_uid=robot_uid
    )
    if rl is None:
        raise HTTPException(status_code=404, detail="no_location")
    device = device_repo.get_device(db, rl.device_id)
    loc_state = next(
        (
            s
            for s in location_service.list_robot_location_states(db, actor=ctx.user)
            if s[0].id == robot.id
        ),
        None,
    )
    return _rl_to_response(
        rl,
        robot.robot_uid,
        device.device_id if device is not None else "",
        utcnow(),
        robot_online=loc_state[4] if loc_state else None,
        location_status=loc_state[5] if loc_state else None,
    )


@router.get("/robots/{robot_uid}/locations", tags=["M07 Location"])
def location_history(
    robot_uid: str = Path(min_length=1, max_length=32),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    since: datetime | None = Query(default=None),
    until: datetime | None = Query(default=None),
    ctx: AuthContext = Depends(location_history_access),
    db: Session = Depends(get_db),
):
    items, total, robot = location_service.list_robot_location_history(
        db,
        actor=ctx.user,
        robot_uid=robot_uid,
        limit=limit,
        offset=offset,
        since=since,
        until=until,
    )
    now = utcnow()
    device_map = device_repo.get_devices_by_ids(db, {rl.device_id for rl in items})
    out = [
        _rl_to_response(
            rl,
            robot.robot_uid,
            device_map[rl.device_id].device_id if rl.device_id in device_map else "",
            now,
        )
        for rl in items
    ]
    return {"items": out, "total": total, "limit": limit, "offset": offset}


# Sensor positions
@router.put(
    "/devices/{device_id}/position",
    response_model=SensorPositionResponse,
    tags=["M07 Location"],
)
def upsert_position(
    payload: SensorPositionUpsertRequest,
    request: Request,
    device_id: str = Path(min_length=1, max_length=32),
    ctx: AuthContext = Depends(location_mutation_access),
    db: Session = Depends(get_db),
):
    sp = location_service.upsert_sensor_position(
        db,
        actor=ctx.user,
        device_id=device_id,
        payload=payload,
        ip_address=client_ip_from_request(request),
    )
    device = device_repo.get_device(db, sp.device_id)
    return _sp_to_response(sp, device.device_id if device is not None else device_id)


@router.get(
    "/farms/positions",
    response_model=list[SensorPositionResponse],
    tags=["M07 Location"],
)
def list_positions(
    ctx: AuthContext = Depends(location_access),
    db: Session = Depends(get_db),
):
    sps = location_service.list_sensor_positions(db, ctx.user)
    device_map = device_repo.get_devices_by_ids(db, {sp.device_id for sp in sps})
    return [
        _sp_to_response(
            sp,
            device_map[sp.device_id].device_id if sp.device_id in device_map else "",
        )
        for sp in sps
        if sp.device_id in device_map
    ]


# Farm map

def _build_farm_map(db: Session, actor) -> FarmMapResponse:
    fb, zones, sps, _robot_locs, _last_update = (
        location_service.get_location_overview_data(db, actor=actor)
    )
    states = location_service.list_robot_location_states(db, actor=actor)
    now = utcnow()
    fb_resp = _fb_to_response(fb) if fb is not None else None
    zone_resps = [_zone_to_response(z) for z in zones]
    device_ids = {sp.device_id for sp in sps} | {
        rl.device_id for _r, rl, *_rest in states if rl is not None
    }
    device_map = device_repo.get_devices_by_ids(db, device_ids)
    sp_resps = [
        _sp_to_response(sp, device_map[sp.device_id].device_id)
        for sp in sps
        if sp.device_id in device_map
    ]
    robot_entries: list[RobotMapState] = []
    latest_rl_resp = None
    latest_key = None
    robot_locations_count = 0
    for robot, rl, _age, _freshness, online, status in states:
        loc_resp = None
        if rl is not None:
            robot_locations_count += 1
            device_id = (
                device_map[rl.device_id].device_id if rl.device_id in device_map else ""
            )
            loc_resp = _rl_to_response(
                rl,
                robot.robot_uid,
                device_id,
                now,
                robot_online=online,
                location_status=status,
            )
            received = ensure_utc(rl.received_at)
            key = (received.timestamp() if received is not None else 0.0, rl.id)
            if latest_key is None or key > latest_key:
                latest_key = key
                latest_rl_resp = loc_resp
        robot_entries.append(
            RobotMapState(
                robot_uid=robot.robot_uid,
                name=robot.name,
                online=online,
                location_status=status,
                latest_location=loc_resp,
            )
        )
    return FarmMapResponse(
        generated_at=now,
        farm_boundary=fb_resp,
        zones=zone_resps,
        sensor_positions=sp_resps,
        latest_robot_location=latest_rl_resp,
        robot_locations_count=robot_locations_count,
        robots=robot_entries,
    )


@router.get("/farms/map", response_model=FarmMapResponse, tags=["M07 Location"])
def farm_map(
    ctx: AuthContext = Depends(location_access),
    db: Session = Depends(get_db),
):
    return _build_farm_map(db, ctx.user)


@router.get("/farms/location/stream", tags=["M07 Location"])
async def location_stream(
    request: Request,
    ctx: AuthContext = Depends(location_access),
    db: Session = Depends(get_db),
):
    """Interim SSE transport for location updates (M12 MQTT pending).

    Emits an initial ``snapshot`` event with the caller's authorized map
    state, then incremental domain events with sequence IDs. Supports
    ``Last-Event-ID`` resume. Events are filtered strictly to accessible
    robots and owner-scoped farm events, and malformed events are skipped.
    """
    allowed_ids = robot_service.accessible_robot_ids(db, ctx.user)
    actor_id = ctx.user.id
    snapshot_cursor = latest_seq()
    snapshot = _build_farm_map(db, ctx.user)
    resume_cursor = snapshot_cursor
    last_event_id_header = request.headers.get("last-event-id")
    if last_event_id_header and last_event_id_header.isdigit():
        parsed = int(last_event_id_header)
        if 0 <= parsed <= snapshot_cursor:
            resume_cursor = parsed

    async def gen():
        yield (
            f"id: {snapshot_cursor}\nevent: snapshot\n"
            f"data: {snapshot.model_dump_json()}\n\n"
        )
        cursor = resume_cursor
        while True:
            if await request.is_disconnected():
                break
            events, cursor = recent_events_since(
                since_seq=cursor,
                allowed_robot_ids=allowed_ids,
                actor_user_id=actor_id,
            )
            if events:
                for ev in events:
                    seq = ev.get("seq", cursor)
                    ev_type = ev.get("type", "update")
                    yield f"id: {seq}\nevent: {ev_type}\ndata: {json.dumps(ev)}\n\n"
            else:
                yield ": keepalive\n\n"
            await asyncio.sleep(2)

    return StreamingResponse(
        gen(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-store",
            "X-Accel-Buffering": "no",
        },
    )
