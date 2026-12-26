"""M11 HTTP endpoints: Real-Time Digital Twin (read-only over M02/M04/M05/M06/M07)."""

from __future__ import annotations

import asyncio
import json
import time
from datetime import datetime

from fastapi import APIRouter, Depends, Path, Query, Request
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.rate_limit import enforce_digital_twin_read_rate_limit
from app.database.session import get_db
from app.permissions.dependencies import AuthContext, require_permission
from app.schemas.digital_twin import (
    FarmTwinHistoryResponse,
    FarmTwinListResponse,
    FarmTwinMetadataResponse,
    FarmTwinSensorsResponse,
    FarmTwinStateResponse,
    TwinRobotState,
)
from app.services import digital_twin_service, digital_twin_transport

router = APIRouter()


def twin_read_access(
    ctx: AuthContext = Depends(require_permission("dashboard:view")),
) -> AuthContext:
    enforce_digital_twin_read_rate_limit(ctx.user.id)
    return ctx


def twin_history_access(
    ctx: AuthContext = Depends(require_permission("history:view")),
) -> AuthContext:
    enforce_digital_twin_read_rate_limit(ctx.user.id)
    return ctx


@router.get(
    "/digital-twin/farms",
    response_model=FarmTwinListResponse,
    tags=["M11 Digital Twin"],
)
def list_twin_farms(
    ctx: AuthContext = Depends(twin_read_access),
    db: Session = Depends(get_db),
):
    return digital_twin_service.list_accessible_farms(db, actor=ctx.user)


@router.get(
    "/digital-twin/farms/{farm_id}",
    response_model=FarmTwinMetadataResponse,
    tags=["M11 Digital Twin"],
)
def get_twin_farm(
    farm_id: int = Path(ge=1),
    ctx: AuthContext = Depends(twin_read_access),
    db: Session = Depends(get_db),
):
    return digital_twin_service.get_farm_twin_metadata(
        db, actor=ctx.user, farm_id=farm_id
    )


@router.get(
    "/digital-twin/farms/{farm_id}/state",
    response_model=FarmTwinStateResponse,
    tags=["M11 Digital Twin"],
)
def get_twin_farm_state(
    farm_id: int = Path(ge=1),
    ctx: AuthContext = Depends(twin_read_access),
    db: Session = Depends(get_db),
):
    return digital_twin_service.get_farm_twin_state(
        db, actor=ctx.user, farm_id=farm_id
    )


@router.get(
    "/digital-twin/robots/{robot_uid}",
    response_model=TwinRobotState,
    tags=["M11 Digital Twin"],
)
def get_twin_robot(
    robot_uid: str = Path(min_length=1, max_length=32),
    ctx: AuthContext = Depends(twin_read_access),
    db: Session = Depends(get_db),
):
    return digital_twin_service.get_robot_twin(
        db, actor=ctx.user, robot_uid=robot_uid
    )


@router.get(
    "/digital-twin/farms/{farm_id}/sensors",
    response_model=FarmTwinSensorsResponse,
    tags=["M11 Digital Twin"],
)
def list_twin_farm_sensors(
    farm_id: int = Path(ge=1),
    positioned_only: bool = Query(default=False),
    sensor_type: str | None = Query(default=None, max_length=20),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    ctx: AuthContext = Depends(twin_read_access),
    db: Session = Depends(get_db),
):
    return digital_twin_service.list_farm_twin_sensors(
        db,
        actor=ctx.user,
        farm_id=farm_id,
        positioned_only=positioned_only,
        sensor_type=sensor_type,
        limit=limit,
        offset=offset,
    )


@router.get(
    "/digital-twin/farms/{farm_id}/history",
    response_model=FarmTwinHistoryResponse,
    tags=["M11 Digital Twin"],
)
def list_twin_farm_history(
    farm_id: int = Path(ge=1),
    robot_uid: str | None = Query(default=None, min_length=1, max_length=32),
    since: datetime | None = Query(default=None),
    until: datetime | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    ctx: AuthContext = Depends(twin_history_access),
    db: Session = Depends(get_db),
):
    return digital_twin_service.list_farm_twin_history(
        db,
        actor=ctx.user,
        farm_id=farm_id,
        robot_uid=robot_uid,
        since=since,
        until=until,
        limit=limit,
        offset=offset,
    )


@router.get(
    "/digital-twin/farms/{farm_id}/stream",
    tags=["M11 Digital Twin"],
)
async def stream_twin_farm(
    request: Request,
    farm_id: int = Path(ge=1),
    ctx: AuthContext = Depends(twin_read_access),
    db: Session = Depends(get_db),
):
    """Interim SSE stream for M11 Digital Twin (M12 MQTT pending).

    Always emits an initial ``snapshot`` event before streaming incremental
    domain updates scoped strictly to the authorized farmer/farm/robots.
    """
    snapshot, allowed_robot_ids, actor_user_id = (
        digital_twin_service.authorized_stream_context(
            db, actor=ctx.user, farm_id=farm_id
        )
    )
    last_event_id_header = request.headers.get("last-event-id")
    resume_cursor = snapshot.event_cursor
    if last_event_id_header and last_event_id_header.isdigit():
        parsed = int(last_event_id_header)
        if 0 <= parsed <= snapshot.event_cursor:
            resume_cursor = parsed

    async def gen():
        refresh_seconds = get_settings().digital_twin_stream_refresh_seconds
        snapshot_json = snapshot.model_dump_json()
        yield f"id: {snapshot.event_cursor}\nevent: snapshot\ndata: {snapshot_json}\n\n"
        cursor = resume_cursor
        last_emit = time.monotonic()
        while True:
            if await request.is_disconnected():
                break
            events, cursor = digital_twin_transport.poll_events(
                since_seq=cursor,
                allowed_robot_ids=allowed_robot_ids,
                actor_user_id=actor_user_id,
                farm_id=farm_id,
            )
            if events:
                for ev in events:
                    seq = ev.get("seq", cursor)
                    ev_type = ev.get("type", "update")
                    yield f"id: {seq}\nevent: {ev_type}\ndata: {json.dumps(ev)}\n\n"
                last_emit = time.monotonic()
            elif time.monotonic() - last_emit >= refresh_seconds:
                # No id line: a sync hint must not move the client cursor.
                yield f"event: sync\ndata: {json.dumps({'type': 'sync'})}\n\n"
                last_emit = time.monotonic()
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
