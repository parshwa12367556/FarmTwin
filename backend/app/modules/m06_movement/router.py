"""M06 HTTP endpoints: robot movement commands, stop, emergency stop, ACKs."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Header, Path, Query, Request, status
from sqlalchemy.orm import Session

from app.core.cookies import client_ip_from_request, user_agent_from_request
from app.core.rate_limit import enforce_movement_read_rate_limit
from app.database.session import get_db
from app.permissions.dependencies import AuthContext, require_permission
from app.schemas.movement import (
    EmergencyStopRequest,
    EmergencyStopResetRequest,
    EmergencyStopResponse,
    MovementAckRequest,
    MovementAckResponse,
    MovementCommandListResponse,
    MovementCommandRequest,
    MovementCommandResponse,
    MovementEventRequest,
    MovementEventResponse,
    MovementStopRequest,
    RobotControlStateResponse,
)
from app.services import movement_service

router = APIRouter()


def movement_read_access(
    ctx: AuthContext = Depends(require_permission("dashboard:view")),
) -> AuthContext:
    """Check the M01 permission and apply the per-user M06 read limit."""
    enforce_movement_read_rate_limit(ctx.user.id)
    return ctx


def movement_history_access(
    ctx: AuthContext = Depends(require_permission("history:view")),
) -> AuthContext:
    """History access has its own permission and the shared read limit."""
    enforce_movement_read_rate_limit(ctx.user.id)
    return ctx


@router.post(
    "/devices/{device_id}/movement-commands",
    response_model=MovementCommandResponse,
    status_code=status.HTTP_201_CREATED,
    tags=["M06 Movement"],
)
def submit_movement_command(
    payload: MovementCommandRequest,
    request: Request,
    device_id: str = Path(min_length=1, max_length=32),
    ctx: AuthContext = Depends(require_permission("movement:control")),
    db: Session = Depends(get_db),
):
    return movement_service.submit_movement_command(
        db,
        actor=ctx.user,
        device_id=device_id,
        action=payload.action,
        speed_percent=payload.speed_percent,
        duration_seconds=payload.duration_seconds,
        request_id=payload.request_id,
        ip_address=client_ip_from_request(request),
        user_agent=user_agent_from_request(request),
    )


@router.post(
    "/devices/{device_id}/movement-stop",
    response_model=MovementCommandResponse,
    status_code=status.HTTP_201_CREATED,
    tags=["M06 Movement"],
)
def request_movement_stop(
    request: Request,
    payload: MovementStopRequest | None = None,
    device_id: str = Path(min_length=1, max_length=32),
    ctx: AuthContext = Depends(require_permission("movement:control")),
    db: Session = Depends(get_db),
):
    return movement_service.request_stop(
        db,
        actor=ctx.user,
        device_id=device_id,
        request_id=payload.request_id if payload is not None else None,
        ip_address=client_ip_from_request(request),
        user_agent=user_agent_from_request(request),
    )


@router.post(
    "/devices/{device_id}/emergency-stop",
    response_model=EmergencyStopResponse,
    tags=["M06 Movement"],
)
def activate_emergency_stop(
    request: Request,
    payload: EmergencyStopRequest | None = None,
    device_id: str = Path(min_length=1, max_length=32),
    ctx: AuthContext = Depends(require_permission("movement:control")),
    db: Session = Depends(get_db),
):
    return movement_service.activate_emergency_stop(
        db,
        actor=ctx.user,
        device_id=device_id,
        reason=payload.reason if payload is not None else None,
        request_id=payload.request_id if payload is not None else None,
        ip_address=client_ip_from_request(request),
        user_agent=user_agent_from_request(request),
    )


@router.post(
    "/devices/{device_id}/emergency-stop/reset",
    response_model=RobotControlStateResponse,
    tags=["M06 Movement"],
)
def reset_emergency_stop(
    payload: EmergencyStopResetRequest,
    request: Request,
    device_id: str = Path(min_length=1, max_length=32),
    ctx: AuthContext = Depends(require_permission("movement:control")),
    db: Session = Depends(get_db),
):
    return movement_service.reset_emergency_stop(
        db,
        actor=ctx.user,
        device_id=device_id,
        current_password=payload.current_password,
        reason=payload.reason,
        ip_address=client_ip_from_request(request),
        user_agent=user_agent_from_request(request),
    )


@router.get(
    "/devices/{device_id}/control-state",
    response_model=RobotControlStateResponse,
    tags=["M06 Movement"],
)
def get_device_control_state(
    device_id: str = Path(min_length=1, max_length=32),
    ctx: AuthContext = Depends(movement_read_access),
    db: Session = Depends(get_db),
):
    return movement_service.get_control_state(
        db, actor=ctx.user, device_id=device_id
    )


@router.get(
    "/devices/{device_id}/movement-commands/{command_id}",
    response_model=MovementCommandResponse,
    tags=["M06 Movement"],
)
def get_movement_command_status(
    device_id: str = Path(min_length=1, max_length=32),
    command_id: str = Path(min_length=1, max_length=48),
    ctx: AuthContext = Depends(movement_read_access),
    db: Session = Depends(get_db),
):
    return movement_service.get_command_status(
        db, actor=ctx.user, device_id=device_id, command_id=command_id
    )


@router.get(
    "/robots/{robot_uid}/movement-commands",
    response_model=MovementCommandListResponse,
    tags=["M06 Movement"],
)
def list_robot_movement_commands(
    robot_uid: str = Path(min_length=1, max_length=32),
    status_filter: str | None = Query(default=None, alias="status", max_length=20),
    action: str | None = Query(default=None, max_length=20),
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    ctx: AuthContext = Depends(movement_history_access),
    db: Session = Depends(get_db),
):
    return movement_service.list_robot_commands(
        db,
        actor=ctx.user,
        robot_uid=robot_uid,
        status=status_filter,
        action=action,
        limit=limit,
        offset=offset,
    )


@router.post(
    "/devices/{device_id}/movement-commands/{command_id}/ack",
    response_model=MovementAckResponse,
    tags=["M06 Movement"],
)
def acknowledge_movement_command(
    payload: MovementAckRequest,
    request: Request,
    device_id: str = Path(min_length=1, max_length=32),
    command_id: str = Path(min_length=1, max_length=48),
    x_device_id: str | None = Header(default=None, alias="X-Device-Id"),
    x_device_secret: str | None = Header(default=None, alias="X-Device-Secret"),
    db: Session = Depends(get_db),
):
    return movement_service.process_command_ack(
        db,
        device_id=device_id,
        header_device_id=x_device_id,
        device_secret=x_device_secret,
        command_id=command_id,
        schema_version=payload.schema_version,
        message_id=payload.msg_id,
        device_timestamp=payload.ts,
        status=payload.status,
        reason=payload.reason,
        source_ip=client_ip_from_request(request),
    )


@router.post(
    "/devices/{device_id}/movement-events",
    response_model=MovementEventResponse,
    tags=["M06 Movement"],
)
def ingest_movement_event(
    payload: MovementEventRequest,
    request: Request,
    device_id: str = Path(min_length=1, max_length=32),
    x_device_id: str | None = Header(default=None, alias="X-Device-Id"),
    x_device_secret: str | None = Header(default=None, alias="X-Device-Secret"),
    db: Session = Depends(get_db),
):
    return movement_service.process_movement_event(
        db,
        device_id=device_id,
        header_device_id=x_device_id,
        device_secret=x_device_secret,
        schema_version=payload.schema_version,
        message_id=payload.msg_id,
        device_timestamp=payload.ts,
        source=payload.source,
        event_type=payload.event_type,
        source_ip=client_ip_from_request(request),
    )
