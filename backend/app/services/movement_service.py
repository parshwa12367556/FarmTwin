"""Robot movement and control service (M06).

Implements the transport-independent command management layer: strict
validation, safety interlocks, one active movement command per device,
timeout/expiry reconciliation, emergency stop priority, obstacle stop events,
device acknowledgements and audit logging. Physical delivery depends on the
installed transport adapter; the default adapter reports ``not_integrated``
and never claims the ESP32 received a command.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import datetime, timedelta

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.device_security import verify_device_secret
from app.core.exceptions import AppError, validation_error
from app.core.rate_limit import (
    enforce_device_auth_rate_limit,
    enforce_movement_device_rate_limit,
    enforce_movement_robot_rate_limit,
    enforce_movement_user_rate_limit,
)
from app.database.base import ensure_utc, utcnow
from app.models.device import Device, DeviceCredential
from app.models.movement import (
    COMMAND_ID_PREFIX,
    MOVEMENT_ACTIONS,
    MOVEMENT_DIRECTIONS,
    MOVEMENT_SCHEMA_VERSION,
    MOVEMENT_SOURCES,
    MOVEMENT_STATUSES,
    MovementCommand,
    MovementSafetyEvent,
    RobotControlState,
)
from app.models.robot import Robot
from app.models.user import User
from app.repositories import (
    dashboard_repo,
    device_repo,
    movement_repo,
    robot_repo,
)
from app.schemas.movement import (
    EmergencyStopResponse,
    MovementAckResponse,
    MovementCommandListResponse,
    MovementCommandResponse,
    MovementEventResponse,
    RobotControlStateResponse,
)
from app.services import audit_service, device_service, robot_service
from app.services import movement_transport
from app.services.movement_transport import DispatchResult

_DUMMY_SECRET_HASH = "0" * 64


# ---------------------------------------------------------------------------
# Pure helpers
# ---------------------------------------------------------------------------


def control_block_reasons(
    robot: Robot | None,
    device: Device,
    state: RobotControlState | None,
    *,
    online: bool,
) -> list[str]:
    """Return the reasons why a movement command cannot be accepted now."""
    if robot is None:
        return ["device_not_associated"]
    reasons: list[str] = []
    if robot.status != "active":
        reasons.append("robot_inactive")
    if robot.operational_status == "fault":
        reasons.append("robot_fault")
    elif robot.operational_status == "maintenance":
        reasons.append("robot_maintenance")
    if device.status != "active":
        reasons.append("device_inactive")
    if not online:
        reasons.append("device_offline")
    if state is not None:
        if state.emergency_stop_active:
            reasons.append("emergency_stop_active")
        if state.obstacle_stop_active:
            reasons.append("obstacle_stop_active")
    return reasons


def dispatch_status_for(command: MovementCommand) -> str:
    """Derive honest delivery state; never infer delivery from acceptance."""
    if command.dispatched_at is not None:
        return "dispatched"
    if command.status == "failed" and command.reason == "transport_error":
        return "failed"
    if command.transport_name == "not_integrated":
        return "not_integrated"
    return "not_dispatched"


def _state_dispatch_status(transport) -> str:
    return "not_integrated" if transport.name == "not_integrated" else "not_dispatched"


# ---------------------------------------------------------------------------
# Device authentication for device-facing M06 endpoints
# ---------------------------------------------------------------------------


def _auth_failed(
    db: Session,
    *,
    device_id: str | None,
    source_ip: str | None,
    reason: str,
) -> AppError:
    audit_service.record_event(
        db,
        "device_auth_failed",
        ip_address=source_ip,
        metadata={
            "device_id": (device_id or "")[:32] or None,
            "reason": reason,
        },
    )
    db.commit()
    return AppError(
        401,
        "invalid_device_credentials",
        headers={"WWW-Authenticate": "Device"},
    )


def _authenticate_device(
    db: Session,
    *,
    path_device_id: str,
    header_device_id: str | None,
    device_secret: str | None,
    source_ip: str | None,
) -> tuple[Device, DeviceCredential]:
    device: Device | None = None
    if header_device_id and len(header_device_id) <= 64:
        device = device_repo.get_device_by_public_id(db, header_device_id)
    credential = (
        device_repo.get_active_credential(db, device.id) if device else None
    )
    target_hash = credential.secret_hash if credential else _DUMMY_SECRET_HASH
    supplied = device_secret or ""
    valid_secret = verify_device_secret(supplied, target_hash) if supplied else False

    if header_device_id is None or device_secret is None:
        raise _auth_failed(
            db,
            device_id=path_device_id,
            source_ip=source_ip,
            reason="missing_credentials",
        )
    if header_device_id != path_device_id:
        raise _auth_failed(
            db,
            device_id=path_device_id,
            source_ip=source_ip,
            reason="device_mismatch",
        )
    if device is None:
        raise _auth_failed(
            db,
            device_id=path_device_id,
            source_ip=source_ip,
            reason="unknown_device",
        )
    if credential is None:
        raise _auth_failed(
            db,
            device_id=path_device_id,
            source_ip=source_ip,
            reason="no_active_credential",
        )
    if device.status != "active":
        raise _auth_failed(
            db,
            device_id=path_device_id,
            source_ip=source_ip,
            reason="device_inactive",
        )
    if not valid_secret:
        raise _auth_failed(
            db,
            device_id=path_device_id,
            source_ip=source_ip,
            reason="bad_secret",
        )
    return device, credential


# ---------------------------------------------------------------------------
# Lookup and response helpers
# ---------------------------------------------------------------------------


def _accessible_device(db: Session, actor: User, device_id: str) -> Device:
    device = device_repo.get_device_by_public_id(db, device_id)
    if device is None:
        raise AppError(404, "not_found")
    device_service.ensure_device_access(db, actor, device)
    return device


def _robot_for_device(db: Session, device: Device) -> Robot | None:
    association = device_repo.get_active_association_for_device(db, device.id)
    if association is None:
        return None
    return robot_repo.get_robot(db, association.robot_id)


def _reject_command(
    db: Session,
    *,
    actor: User,
    robot: Robot | None,
    device: Device | None,
    action: str | None,
    reason: str,
    status_code: int,
    error: str,
    field: str | None = None,
    message: str | None = None,
    ip_address: str | None = None,
    user_agent: str | None = None,
) -> None:
    audit_service.record_event(
        db,
        "movement_command_rejected",
        actor_user_id=actor.id if actor is not None else None,
        ip_address=ip_address,
        user_agent=user_agent,
        metadata={
            "robot_uid": robot.robot_uid if robot is not None else None,
            "device_id": device.device_id if device is not None else None,
            "action": action,
            "reason": reason,
        },
    )
    db.commit()
    if field is not None and message is not None:
        raise validation_error(field, message)
    raise AppError(status_code, error)


def _to_command_response(
    command: MovementCommand,
    *,
    robot_uid: str,
    device_public_id: str,
) -> MovementCommandResponse:
    return MovementCommandResponse(
        command_id=command.command_id,
        robot_uid=robot_uid,
        device_id=device_public_id,
        action=command.action,
        speed_percent=command.speed_percent,
        duration_seconds=command.duration_seconds,
        status=command.status,
        reason=command.reason,
        request_id=command.request_id,
        transport=command.transport_name,
        dispatch_status=dispatch_status_for(command),
        execution_confirmed=command.execution_confirmed,
        expires_at=command.expires_at,
        dispatched_at=command.dispatched_at,
        acknowledged_at=command.acknowledged_at,
        finished_at=command.finished_at,
        created_at=command.created_at,
        updated_at=command.updated_at,
    )


def _to_control_state_response(
    *,
    robot: Robot,
    device: Device,
    state: RobotControlState | None,
    online: bool,
    now: datetime,
) -> RobotControlStateResponse:
    transport = movement_transport.get_movement_transport()
    reasons = control_block_reasons(robot, device, state, online=online)
    return RobotControlStateResponse(
        generated_at=now,
        robot_uid=robot.robot_uid,
        robot_name=robot.name,
        device_id=device.device_id,
        device_name=device.name,
        robot_status=robot.status,
        robot_operational_status=robot.operational_status,
        device_status=device.status,
        device_online=online,
        control_available=not reasons,
        blocked_reasons=reasons,
        emergency_stop_active=bool(state and state.emergency_stop_active),
        emergency_stop_at=state.emergency_stop_at if state else None,
        emergency_stop_reason=state.emergency_stop_reason if state else None,
        obstacle_stop_active=bool(state and state.obstacle_stop_active),
        obstacle_stop_at=state.obstacle_stop_at if state else None,
        transport=transport.name,
        delivery_available=transport.is_available(),
    )


def _new_command_id(db: Session) -> str:
    for _ in range(5):
        candidate = f"{COMMAND_ID_PREFIX}{uuid.uuid4().hex}"
        if not movement_repo.command_id_exists(db, candidate):
            return candidate
    raise AppError(500, "internal_error")


def _new_command(
    db: Session,
    *,
    robot_id: int,
    device_id: int,
    requested_by_user_id: int | None,
    action: str,
    speed_percent: int | None,
    duration_seconds: int | None,
    request_id: str | None,
    reason: str | None,
    transport_name: str,
    now: datetime,
    expires_at: datetime,
) -> MovementCommand:
    return MovementCommand(
        command_id=_new_command_id(db),
        robot_id=robot_id,
        device_id=device_id,
        requested_by_user_id=requested_by_user_id,
        action=action,
        speed_percent=speed_percent,
        duration_seconds=duration_seconds,
        status="accepted",
        reason=reason,
        request_id=request_id,
        transport_name=transport_name,
        expires_at=expires_at,
    )


def _deliver(
    db: Session,
    command: MovementCommand,
    *,
    robot_uid: str,
    device_public_id: str,
    now: datetime,
    actor_user_id: int | None = None,
    ip_address: str | None = None,
    user_agent: str | None = None,
    raise_on_failure: bool,
) -> bool:
    """Ask the installed transport to deliver one command.

    The default not-integrated transport leaves the command ``accepted`` with
    no ``dispatched_at``. A real adapter must return ``delivered=True`` only
    after the broker accepted the publish.
    """
    transport = movement_transport.get_movement_transport()
    if not transport.is_available():
        return False
    payload = {
        "schema_version": MOVEMENT_SCHEMA_VERSION,
        "command_id": command.command_id,
        "robot_uid": robot_uid,
        "device_id": device_public_id,
        "action": command.action,
        "speed_percent": command.speed_percent,
        "duration_seconds": command.duration_seconds,
        "issued_at": ensure_utc(command.created_at),
        "expires_at": ensure_utc(command.expires_at),
    }
    try:
        result: DispatchResult = transport.dispatch(payload)
    except Exception:
        command.status = "failed"
        command.reason = "transport_error"
        command.finished_at = now
        audit_service.record_event(
            db,
            "movement_command_failed",
            actor_user_id=actor_user_id,
            ip_address=ip_address,
            user_agent=user_agent,
            metadata={
                "command_id": command.command_id,
                "robot_uid": robot_uid,
                "device_id": device_public_id,
                "action": command.action,
                "reason": "transport_error",
            },
        )
        db.commit()
        if raise_on_failure:
            raise AppError(503, "transport_unavailable")
        return False
    if result.delivered:
        command.status = "dispatched"
        command.dispatched_at = now
        audit_service.record_event(
            db,
            "movement_command_dispatched",
            actor_user_id=actor_user_id,
            ip_address=ip_address,
            user_agent=user_agent,
            metadata={
                "command_id": command.command_id,
                "robot_uid": robot_uid,
                "device_id": device_public_id,
                "action": command.action,
                "transport": result.transport,
            },
        )
        return True
    command.status = "failed"
    command.reason = "transport_rejected"
    command.finished_at = now
    audit_service.record_event(
        db,
        "movement_command_failed",
        actor_user_id=actor_user_id,
        ip_address=ip_address,
        user_agent=user_agent,
        metadata={
            "command_id": command.command_id,
            "robot_uid": robot_uid,
            "device_id": device_public_id,
            "action": command.action,
            "reason": "transport_rejected",
        },
    )
    db.commit()
    if raise_on_failure:
        raise AppError(503, "transport_unavailable")
    return False


# ---------------------------------------------------------------------------
# Timeout and expiry reconciliation (lazy, no background worker)
# ---------------------------------------------------------------------------


def _queue_safety_stop(
    db: Session,
    *,
    robot: Robot | None,
    device: Device | None,
    reason: str,
    now: datetime,
) -> None:
    if robot is None or device is None:
        return
    settings = get_settings()
    transport = movement_transport.get_movement_transport()
    stop = _new_command(
        db,
        robot_id=robot.id,
        device_id=device.id,
        requested_by_user_id=None,
        action="stop",
        speed_percent=None,
        duration_seconds=None,
        request_id=None,
        reason=reason[:100],
        transport_name=transport.name,
        now=now,
        expires_at=now + timedelta(seconds=settings.movement_command_expiry_seconds),
    )
    movement_repo.add_command(db, stop)
    audit_service.record_event(
        db,
        "movement_stop_queued",
        metadata={
            "command_id": stop.command_id,
            "robot_uid": robot.robot_uid,
            "device_id": device.device_id,
            "reason": reason,
        },
    )
    _deliver(
        db,
        stop,
        robot_uid=robot.robot_uid,
        device_public_id=device.device_id,
        now=now,
        raise_on_failure=False,
    )


def reconcile_scope(
    db: Session,
    *,
    now: datetime | None = None,
    device_ids: list[int] | None = None,
    robot_ids: list[int] | None = None,
) -> int:
    """Mark expired or unacknowledged commands timed out and queue a stop.

    Runs lazily on scoped requests because the approved deployment has no
    background worker. Only commands inside the given scope are processed.
    """
    settings = get_settings()
    current = now or utcnow()
    ack_cutoff = current - timedelta(
        seconds=settings.movement_command_timeout_seconds
    )
    commands = movement_repo.list_open_commands(
        db,
        device_ids=device_ids,
        robot_ids=robot_ids,
        now=current,
        ack_cutoff=ack_cutoff,
        limit=200,
    )
    if not commands:
        return 0
    changed = 0
    for command in commands:
        robot = robot_repo.get_robot(db, command.robot_id)
        device = device_repo.get_device(db, command.device_id)
        dispatched_at = ensure_utc(command.dispatched_at)
        expires_at = ensure_utc(command.expires_at)
        if dispatched_at is not None:
            ack_timed_out = dispatched_at <= ack_cutoff
            expired = expires_at is not None and expires_at <= current
            if not ack_timed_out and not expired:
                continue
            reason = "ack_timeout" if ack_timed_out else "command_expired"
        else:
            if expires_at is None or expires_at > current:
                continue
            reason = "expired_before_dispatch"
        command.status = "timed_out"
        command.reason = reason
        command.finished_at = current
        changed += 1
        audit_service.record_event(
            db,
            "movement_command_timed_out",
            metadata={
                "command_id": command.command_id,
                "robot_uid": robot.robot_uid if robot else None,
                "device_id": device.device_id if device else None,
                "action": command.action,
                "reason": reason,
            },
        )
        if command.action in MOVEMENT_DIRECTIONS:
            _queue_safety_stop(
                db,
                robot=robot,
                device=device,
                reason=reason,
                now=current,
            )
    if changed:
        db.commit()
    return changed


# ---------------------------------------------------------------------------
# Command submission
# ---------------------------------------------------------------------------


def _validate_command_limits(
    speed_percent: int,
    duration_seconds: int,
    settings,
) -> tuple[str | None, str | None]:
    if not (
        settings.movement_min_speed_percent
        <= speed_percent
        <= settings.movement_max_speed_percent
    ):
        return (
            "speed_percent",
            "Speed must be between "
            f"{settings.movement_min_speed_percent} and "
            f"{settings.movement_max_speed_percent} percent",
        )
    if not (
        1 <= duration_seconds <= settings.movement_max_duration_seconds
    ):
        return (
            "duration_seconds",
            "Duration must be between 1 and "
            f"{settings.movement_max_duration_seconds} seconds",
        )
    return None, None


def submit_movement_command(
    db: Session,
    *,
    actor: User,
    device_id: str,
    action: str,
    speed_percent: int,
    duration_seconds: int,
    request_id: str | None = None,
    ip_address: str | None = None,
    user_agent: str | None = None,
) -> MovementCommandResponse:
    settings = get_settings()
    enforce_movement_user_rate_limit(actor.id)
    device = _accessible_device(db, actor, device_id)
    robot = _robot_for_device(db, device)
    if robot is None:
        _reject_command(
            db,
            actor=actor,
            robot=None,
            device=device,
            action=action,
            reason="device_not_associated",
            status_code=409,
            error="device_not_associated",
            ip_address=ip_address,
            user_agent=user_agent,
        )
    enforce_movement_robot_rate_limit(robot.id)
    if action not in MOVEMENT_DIRECTIONS:
        _reject_command(
            db,
            actor=actor,
            robot=robot,
            device=device,
            action=action,
            reason="invalid_action",
            status_code=422,
            error="validation_error",
            field="action",
            message="Movement action must be forward, backward, left or right",
            ip_address=ip_address,
            user_agent=user_agent,
        )
    field, message = _validate_command_limits(
        speed_percent, duration_seconds, settings
    )
    if field is not None and message is not None:
        _reject_command(
            db,
            actor=actor,
            robot=robot,
            device=device,
            action=action,
            reason=field,
            status_code=422,
            error="validation_error",
            field=field,
            message=message,
            ip_address=ip_address,
            user_agent=user_agent,
        )

    now = utcnow()
    robot_uid = robot.robot_uid
    public_device_id = device.device_id
    device_internal_id = device.id
    robot_internal_id = robot.id
    reconcile_scope(db, now=now, device_ids=[device_internal_id])

    state = movement_repo.get_control_state(db, robot_internal_id)
    if state is not None and state.emergency_stop_active:
        _reject_command(
            db,
            actor=actor,
            robot=robot,
            device=device,
            action=action,
            reason="emergency_stop_active",
            status_code=409,
            error="emergency_stop_active",
            ip_address=ip_address,
            user_agent=user_agent,
        )
    if state is not None and state.obstacle_stop_active:
        _reject_command(
            db,
            actor=actor,
            robot=robot,
            device=device,
            action=action,
            reason="obstacle_stop_active",
            status_code=409,
            error="obstacle_stop_active",
            ip_address=ip_address,
            user_agent=user_agent,
        )
    if robot.status != "active":
        _reject_command(
            db,
            actor=actor,
            robot=robot,
            device=device,
            action=action,
            reason="robot_inactive",
            status_code=409,
            error="robot_inactive",
            ip_address=ip_address,
            user_agent=user_agent,
        )
    if robot.operational_status in ("fault", "maintenance"):
        error = (
            "robot_fault"
            if robot.operational_status == "fault"
            else "robot_maintenance"
        )
        _reject_command(
            db,
            actor=actor,
            robot=robot,
            device=device,
            action=action,
            reason=error,
            status_code=409,
            error=error,
            ip_address=ip_address,
            user_agent=user_agent,
        )
    if device.status != "active":
        _reject_command(
            db,
            actor=actor,
            robot=robot,
            device=device,
            action=action,
            reason="device_inactive",
            status_code=409,
            error="device_inactive",
            ip_address=ip_address,
            user_agent=user_agent,
        )
    if not device_service.is_online(device, settings, now):
        _reject_command(
            db,
            actor=actor,
            robot=robot,
            device=device,
            action=action,
            reason="device_offline",
            status_code=409,
            error="device_offline",
            ip_address=ip_address,
            user_agent=user_agent,
        )
    if request_id is not None:
        existing = movement_repo.get_command_by_request_id(
            db, device_internal_id, request_id
        )
        if existing is not None:
            _reject_command(
                db,
                actor=actor,
                robot=robot,
                device=device,
                action=action,
                reason="duplicate_request_id",
                status_code=409,
                error="replay_detected",
                ip_address=ip_address,
                user_agent=user_agent,
            )
    if movement_repo.list_active_movements(
        db, device_internal_id=device_internal_id
    ):
        _reject_command(
            db,
            actor=actor,
            robot=robot,
            device=device,
            action=action,
            reason="command_in_progress",
            status_code=409,
            error="command_in_progress",
            ip_address=ip_address,
            user_agent=user_agent,
        )

    transport = movement_transport.get_movement_transport()
    command = _new_command(
        db,
        robot_id=robot_internal_id,
        device_id=device_internal_id,
        requested_by_user_id=actor.id,
        action=action,
        speed_percent=speed_percent,
        duration_seconds=duration_seconds,
        request_id=request_id,
        reason=None,
        transport_name=transport.name,
        now=now,
        expires_at=now + timedelta(seconds=settings.movement_command_expiry_seconds),
    )
    try:
        movement_repo.add_command(db, command)
    except IntegrityError:
        db.rollback()
        if request_id is not None and movement_repo.get_command_by_request_id(
            db, device_internal_id, request_id
        ):
            reason, error = "duplicate_request_id", "replay_detected"
        else:
            reason, error = "command_in_progress", "command_in_progress"
        audit_service.record_event(
            db,
            "movement_command_rejected",
            actor_user_id=actor.id,
            ip_address=ip_address,
            user_agent=user_agent,
            metadata={
                "robot_uid": robot_uid,
                "device_id": public_device_id,
                "action": action,
                "reason": reason,
            },
        )
        db.commit()
        raise AppError(409, error)

    audit_service.record_event(
        db,
        "movement_command_accepted",
        actor_user_id=actor.id,
        ip_address=ip_address,
        user_agent=user_agent,
        metadata={
            "command_id": command.command_id,
            "robot_uid": robot_uid,
            "device_id": public_device_id,
            "action": action,
            "speed_percent": speed_percent,
            "duration_seconds": duration_seconds,
        },
    )
    _deliver(
        db,
        command,
        robot_uid=robot_uid,
        device_public_id=public_device_id,
        now=now,
        actor_user_id=actor.id,
        ip_address=ip_address,
        user_agent=user_agent,
        raise_on_failure=True,
    )
    db.commit()
    db.refresh(command)
    return _to_command_response(
        command, robot_uid=robot_uid, device_public_id=public_device_id
    )


def request_stop(
    db: Session,
    *,
    actor: User,
    device_id: str,
    request_id: str | None = None,
    ip_address: str | None = None,
    user_agent: str | None = None,
) -> MovementCommandResponse:
    settings = get_settings()
    enforce_movement_user_rate_limit(actor.id)
    device = _accessible_device(db, actor, device_id)
    robot = _robot_for_device(db, device)
    if robot is None:
        _reject_command(
            db,
            actor=actor,
            robot=None,
            device=device,
            action="stop",
            reason="device_not_associated",
            status_code=409,
            error="device_not_associated",
            ip_address=ip_address,
            user_agent=user_agent,
        )
    enforce_movement_robot_rate_limit(robot.id)
    now = utcnow()
    robot_uid = robot.robot_uid
    public_device_id = device.device_id
    reconcile_scope(db, now=now, device_ids=[device.id])
    if request_id is not None and movement_repo.get_command_by_request_id(
        db, device.id, request_id
    ):
        _reject_command(
            db,
            actor=actor,
            robot=robot,
            device=device,
            action="stop",
            reason="duplicate_request_id",
            status_code=409,
            error="replay_detected",
            ip_address=ip_address,
            user_agent=user_agent,
        )

    for active in movement_repo.list_active_movements(
        db, device_internal_id=device.id
    ):
        active.status = "cancelled"
        active.reason = "stop_requested"
        active.finished_at = now
        audit_service.record_event(
            db,
            "movement_command_cancelled",
            actor_user_id=actor.id,
            ip_address=ip_address,
            user_agent=user_agent,
            metadata={
                "command_id": active.command_id,
                "robot_uid": robot_uid,
                "device_id": public_device_id,
                "action": active.action,
                "reason": "stop_requested",
            },
        )

    transport = movement_transport.get_movement_transport()
    command = _new_command(
        db,
        robot_id=robot.id,
        device_id=device.id,
        requested_by_user_id=actor.id,
        action="stop",
        speed_percent=None,
        duration_seconds=None,
        request_id=request_id,
        reason=None,
        transport_name=transport.name,
        now=now,
        expires_at=now + timedelta(seconds=settings.movement_command_expiry_seconds),
    )
    try:
        movement_repo.add_command(db, command)
    except IntegrityError:
        db.rollback()
        audit_service.record_event(
            db,
            "movement_command_rejected",
            actor_user_id=actor.id,
            ip_address=ip_address,
            user_agent=user_agent,
            metadata={
                "robot_uid": robot_uid,
                "device_id": public_device_id,
                "action": "stop",
                "reason": "duplicate_request_id",
            },
        )
        db.commit()
        raise AppError(409, "replay_detected")

    audit_service.record_event(
        db,
        "movement_command_accepted",
        actor_user_id=actor.id,
        ip_address=ip_address,
        user_agent=user_agent,
        metadata={
            "command_id": command.command_id,
            "robot_uid": robot_uid,
            "device_id": public_device_id,
            "action": "stop",
        },
    )
    _deliver(
        db,
        command,
        robot_uid=robot_uid,
        device_public_id=public_device_id,
        now=now,
        actor_user_id=actor.id,
        ip_address=ip_address,
        user_agent=user_agent,
        raise_on_failure=True,
    )
    db.commit()
    db.refresh(command)
    return _to_command_response(
        command, robot_uid=robot_uid, device_public_id=public_device_id
    )


def activate_emergency_stop(
    db: Session,
    *,
    actor: User,
    device_id: str,
    reason: str | None = None,
    request_id: str | None = None,
    ip_address: str | None = None,
    user_agent: str | None = None,
) -> EmergencyStopResponse:
    settings = get_settings()
    enforce_movement_user_rate_limit(actor.id)
    device = _accessible_device(db, actor, device_id)
    robot = _robot_for_device(db, device)
    if robot is None:
        _reject_command(
            db,
            actor=actor,
            robot=None,
            device=device,
            action="emergency_stop",
            reason="device_not_associated",
            status_code=409,
            error="device_not_associated",
            ip_address=ip_address,
            user_agent=user_agent,
        )
    enforce_movement_robot_rate_limit(robot.id)
    now = utcnow()
    robot_uid = robot.robot_uid
    public_device_id = device.device_id
    reconcile_scope(db, now=now, device_ids=[device.id])
    if request_id is not None and movement_repo.get_command_by_request_id(
        db, device.id, request_id
    ):
        _reject_command(
            db,
            actor=actor,
            robot=robot,
            device=device,
            action="emergency_stop",
            reason="duplicate_request_id",
            status_code=409,
            error="replay_detected",
            ip_address=ip_address,
            user_agent=user_agent,
        )

    state = movement_repo.get_control_state(db, robot.id)
    already_active = bool(state and state.emergency_stop_active)
    if state is None:
        state = RobotControlState(robot_id=robot.id)
        movement_repo.add_control_state(db, state)
    state.emergency_stop_active = True
    state.emergency_stop_at = now
    state.emergency_stop_by_user_id = actor.id
    state.emergency_stop_reason = reason

    for active in movement_repo.list_active_movements(db, robot_id=robot.id):
        active.status = "stopped_safety"
        active.reason = "emergency_stop"
        active.finished_at = now
        audit_service.record_event(
            db,
            "movement_command_stopped_safety",
            actor_user_id=actor.id,
            ip_address=ip_address,
            user_agent=user_agent,
            metadata={
                "command_id": active.command_id,
                "robot_uid": robot_uid,
                "device_id": public_device_id,
                "action": active.action,
                "reason": "emergency_stop",
            },
        )

    transport = movement_transport.get_movement_transport()
    command = _new_command(
        db,
        robot_id=robot.id,
        device_id=device.id,
        requested_by_user_id=actor.id,
        action="emergency_stop",
        speed_percent=None,
        duration_seconds=None,
        request_id=request_id,
        reason=(reason[:100] if reason else None),
        transport_name=transport.name,
        now=now,
        expires_at=now + timedelta(seconds=settings.movement_command_expiry_seconds),
    )
    try:
        movement_repo.add_command(db, command)
    except IntegrityError:
        db.rollback()
        audit_service.record_event(
            db,
            "movement_command_rejected",
            actor_user_id=actor.id,
            ip_address=ip_address,
            user_agent=user_agent,
            metadata={
                "robot_uid": robot_uid,
                "device_id": public_device_id,
                "action": "emergency_stop",
                "reason": "duplicate_request_id",
            },
        )
        db.commit()
        raise AppError(409, "replay_detected")

    audit_service.record_event(
        db,
        "movement_command_accepted",
        actor_user_id=actor.id,
        ip_address=ip_address,
        user_agent=user_agent,
        metadata={
            "command_id": command.command_id,
            "robot_uid": robot_uid,
            "device_id": public_device_id,
            "action": "emergency_stop",
        },
    )
    audit_service.record_event(
        db,
        "movement_emergency_stop_activated",
        actor_user_id=actor.id,
        ip_address=ip_address,
        user_agent=user_agent,
        metadata={
            "robot_uid": robot_uid,
            "device_id": public_device_id,
            "already_active": already_active,
            "reason": reason,
        },
    )
    _deliver(
        db,
        command,
        robot_uid=robot_uid,
        device_public_id=public_device_id,
        now=now,
        actor_user_id=actor.id,
        ip_address=ip_address,
        user_agent=user_agent,
        raise_on_failure=True,
    )
    db.commit()
    db.refresh(command)
    db.refresh(state)
    return EmergencyStopResponse(
        command=_to_command_response(
            command, robot_uid=robot_uid, device_public_id=public_device_id
        ),
        control_state=_to_control_state_response(
            robot=robot,
            device=device,
            state=state,
            online=device_service.is_online(device, settings, now),
            now=now,
        ),
    )


def reset_emergency_stop(
    db: Session,
    *,
    actor: User,
    device_id: str,
    current_password: str | None,
    reason: str | None = None,
    ip_address: str | None = None,
    user_agent: str | None = None,
) -> RobotControlStateResponse:
    settings = get_settings()
    robot_service.require_admin_with_reauth(actor, current_password)
    enforce_movement_user_rate_limit(actor.id)
    device = _accessible_device(db, actor, device_id)
    robot = _robot_for_device(db, device)
    if robot is None:
        raise AppError(409, "device_not_associated")
    enforce_movement_robot_rate_limit(robot.id)
    now = utcnow()
    reconcile_scope(db, now=now, device_ids=[device.id])
    state = movement_repo.get_control_state(db, robot.id)
    if state is None:
        state = RobotControlState(robot_id=robot.id)
        movement_repo.add_control_state(db, state)
        db.commit()
        db.refresh(state)
    elif state.emergency_stop_active:
        state.emergency_stop_active = False
        state.emergency_stop_at = now
        state.emergency_stop_by_user_id = actor.id
        state.emergency_stop_reason = None
        audit_service.record_event(
            db,
            "movement_emergency_stop_reset",
            actor_user_id=actor.id,
            ip_address=ip_address,
            user_agent=user_agent,
            metadata={
                "robot_uid": robot.robot_uid,
                "device_id": device.device_id,
                "reason": reason,
            },
        )
        db.commit()
        db.refresh(state)
    return _to_control_state_response(
        robot=robot,
        device=device,
        state=state,
        online=device_service.is_online(device, settings, now),
        now=now,
    )


# ---------------------------------------------------------------------------
# Device acknowledgements and safety events
# ---------------------------------------------------------------------------


def _reject_ack(
    db: Session,
    *,
    device: Device,
    command_id: str,
    reason: str,
    status_code: int,
    error: str,
    field: str | None = None,
    message: str | None = None,
    ip_address: str | None = None,
) -> None:
    audit_service.record_event(
        db,
        "movement_ack_rejected",
        ip_address=ip_address,
        metadata={
            "device_id": device.device_id,
            "command_id": command_id[:48],
            "reason": reason,
        },
    )
    db.commit()
    if field is not None and message is not None:
        raise validation_error(field, message)
    raise AppError(status_code, error)


def process_command_ack(
    db: Session,
    *,
    device_id: str,
    header_device_id: str | None,
    device_secret: str | None,
    command_id: str,
    schema_version: str,
    message_id: str,
    device_timestamp: datetime,
    status: str,
    reason: str | None = None,
    source_ip: str | None = None,
) -> MovementAckResponse:
    settings = get_settings()
    enforce_device_auth_rate_limit(source_ip)
    enforce_movement_device_rate_limit(device_id, source_ip)
    now = utcnow()
    device, credential = _authenticate_device(
        db,
        path_device_id=device_id,
        header_device_id=header_device_id,
        device_secret=device_secret,
        source_ip=source_ip,
    )
    if schema_version != MOVEMENT_SCHEMA_VERSION:
        _reject_ack(
            db,
            device=device,
            command_id=command_id,
            reason="schema_version",
            status_code=422,
            error="validation_error",
            field="schema_version",
            message="Unsupported schema version",
            ip_address=source_ip,
        )
    recorded_at = ensure_utc(device_timestamp)
    if recorded_at is None:
        _reject_ack(
            db,
            device=device,
            command_id=command_id,
            reason="timestamp_required",
            status_code=422,
            error="validation_error",
            field="ts",
            message="Timestamp is required",
            ip_address=source_ip,
        )
    if abs((now - recorded_at).total_seconds()) > settings.heartbeat_max_clock_skew_seconds:
        _reject_ack(
            db,
            device=device,
            command_id=command_id,
            reason="timestamp_skew",
            status_code=422,
            error="validation_error",
            field="ts",
            message="Device timestamp is outside the allowed clock skew",
            ip_address=source_ip,
        )

    command = movement_repo.get_command_for_device(db, device.id, command_id)
    if command is None:
        _reject_ack(
            db,
            device=device,
            command_id=command_id,
            reason="unknown_command",
            status_code=404,
            error="not_found",
            ip_address=source_ip,
        )
    reconcile_scope(db, now=now, device_ids=[device.id])
    db.refresh(command)
    robot = robot_repo.get_robot(db, command.robot_id)
    robot_uid = robot.robot_uid if robot is not None else ""
    public_device_id = device.device_id

    if command.dispatched_at is None:
        _reject_ack(
            db,
            device=device,
            command_id=command_id,
            reason="command_not_dispatched",
            status_code=409,
            error="command_not_dispatched",
            ip_address=source_ip,
        )
    if command.status not in ("dispatched", "acknowledged"):
        _reject_ack(
            db,
            device=device,
            command_id=command_id,
            reason="invalid_state",
            status_code=409,
            error="command_not_acknowledgeable",
            ip_address=source_ip,
        )
    if command.status == "acknowledged" and status not in ("executed", "failed"):
        _reject_ack(
            db,
            device=device,
            command_id=command_id,
            reason="invalid_state",
            status_code=409,
            error="command_not_acknowledgeable",
            ip_address=source_ip,
        )

    command.ack_message_id = message_id
    current_status = command.status
    if status == "accepted":
        command.status = "acknowledged"
        command.acknowledged_at = now
        if reason:
            command.reason = reason[:100]
        event_type = "movement_command_acknowledged"
    elif status == "executed":
        command.status = "completed"
        if command.acknowledged_at is None:
            command.acknowledged_at = now
        command.finished_at = now
        if reason:
            command.reason = reason[:100]
        event_type = "movement_command_completed"
    elif status == "rejected":
        command.status = "rejected"
        command.finished_at = now
        command.reason = (reason or "device_rejected")[:100]
        event_type = "movement_command_device_rejected"
    else:
        command.status = "failed"
        command.finished_at = now
        command.reason = (reason or "device_failed")[:100]
        event_type = "movement_command_failed"

    audit_service.record_event(
        db,
        event_type,
        metadata={
            "command_id": command.command_id,
            "robot_uid": robot_uid,
            "device_id": public_device_id,
            "action": command.action,
            "previous_status": current_status,
            "status": command.status,
            "reason": reason,
        },
    )
    device.last_seen_at = now
    if source_ip:
        device.last_ip = source_ip[:64]
    credential.last_used_at = now
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        audit_service.record_event(
            db,
            "movement_ack_replayed",
            ip_address=source_ip,
            metadata={
                "device_id": public_device_id,
                "command_id": command_id[:48],
            },
        )
        db.commit()
        raise AppError(409, "replay_detected")
    db.refresh(command)
    return MovementAckResponse(
        accepted=True,
        device_id=public_device_id,
        command_id=command.command_id,
        message_id=message_id,
        status=command.status,
    )


def process_movement_event(
    db: Session,
    *,
    device_id: str,
    header_device_id: str | None,
    device_secret: str | None,
    schema_version: str,
    message_id: str,
    device_timestamp: datetime,
    source: str,
    event_type: str,
    source_ip: str | None = None,
) -> MovementEventResponse:
    settings = get_settings()
    enforce_device_auth_rate_limit(source_ip)
    enforce_movement_device_rate_limit(device_id, source_ip)
    now = utcnow()
    device, credential = _authenticate_device(
        db,
        path_device_id=device_id,
        header_device_id=header_device_id,
        device_secret=device_secret,
        source_ip=source_ip,
    )

    def reject(field: str, message: str, reason: str) -> None:
        audit_service.record_event(
            db,
            "movement_event_rejected",
            ip_address=source_ip,
            metadata={"device_id": device.device_id, "reason": reason},
        )
        db.commit()
        raise validation_error(field, message)

    if schema_version != MOVEMENT_SCHEMA_VERSION:
        reject("schema_version", "Unsupported schema version", "schema_version")
    recorded_at = ensure_utc(device_timestamp)
    if recorded_at is None:
        reject("ts", "Timestamp is required", "timestamp_required")
    if abs((now - recorded_at).total_seconds()) > settings.heartbeat_max_clock_skew_seconds:
        reject("ts", "Device timestamp is outside the allowed clock skew", "timestamp_skew")
    if event_type not in ("obstacle_stop", "obstacle_clear"):
        reject("event_type", "Invalid movement event type", "event_type")
    if source not in MOVEMENT_SOURCES:
        reject("source", "Source must be 'measured' or 'simulated'", "source_invalid")
    if device.device_type == "simulator" and source != "simulated":
        reject("source", "Simulator devices must send source 'simulated'", "source_mismatch")
    if device.device_type == "rover" and source != "measured":
        reject("source", "Rover devices must send source 'measured'", "source_mismatch")

    event = MovementSafetyEvent(
        device_id=device.id,
        message_id=message_id,
        schema_version=schema_version,
        event_type=event_type,
        recorded_at=recorded_at,
        received_at=now,
    )
    public_device_id = device.device_id
    try:
        movement_repo.add_safety_event(db, event)
    except IntegrityError:
        db.rollback()
        audit_service.record_event(
            db,
            "movement_event_replayed",
            ip_address=source_ip,
            metadata={"device_id": public_device_id, "message_id": message_id},
        )
        db.commit()
        raise AppError(409, "replay_detected")

    association = device_repo.get_active_association_for_device(db, device.id)
    robot = (
        robot_repo.get_robot(db, association.robot_id)
        if association is not None
        else None
    )
    obstacle_active: bool | None = None
    if robot is not None:
        state = movement_repo.get_control_state(db, robot.id)
        if state is None:
            state = RobotControlState(robot_id=robot.id)
            movement_repo.add_control_state(db, state)
        if event_type == "obstacle_stop":
            state.obstacle_stop_active = True
            state.obstacle_stop_at = now
            for active in movement_repo.list_active_movements(
                db, robot_id=robot.id
            ):
                active.status = "stopped_safety"
                active.reason = "obstacle_stop"
                active.finished_at = now
                audit_service.record_event(
                    db,
                    "movement_command_stopped_safety",
                    metadata={
                        "command_id": active.command_id,
                        "robot_uid": robot.robot_uid,
                        "device_id": public_device_id,
                        "action": active.action,
                        "reason": "obstacle_stop",
                    },
                )
            audit_service.record_event(
                db,
                "movement_obstacle_stop",
                metadata={
                    "robot_uid": robot.robot_uid,
                    "device_id": public_device_id,
                },
            )
        else:
            state.obstacle_stop_active = False
            state.obstacle_stop_at = now
            audit_service.record_event(
                db,
                "movement_obstacle_cleared",
                metadata={
                    "robot_uid": robot.robot_uid,
                    "device_id": public_device_id,
                },
            )
        obstacle_active = bool(state.obstacle_stop_active)

    device.last_seen_at = now
    if source_ip:
        device.last_ip = source_ip[:64]
    credential.last_used_at = now
    db.commit()
    db.refresh(event)
    return MovementEventResponse(
        accepted=True,
        device_id=public_device_id,
        robot_uid=robot.robot_uid if robot is not None else None,
        message_id=event.message_id,
        event_type=event.event_type,
        recorded_at=event.recorded_at,
        received_at=event.received_at,
        obstacle_stop_active=obstacle_active,
    )


# ---------------------------------------------------------------------------
# Reads
# ---------------------------------------------------------------------------


def get_command_status(
    db: Session,
    *,
    actor: User,
    device_id: str,
    command_id: str,
) -> MovementCommandResponse:
    now = utcnow()
    device = _accessible_device(db, actor, device_id)
    reconcile_scope(db, now=now, device_ids=[device.id])
    command = movement_repo.get_command_for_device(db, device.id, command_id)
    if command is None:
        raise AppError(404, "not_found")
    robot = robot_repo.get_robot(db, command.robot_id)
    return _to_command_response(
        command,
        robot_uid=robot.robot_uid if robot is not None else "",
        device_public_id=device.device_id,
    )


def list_robot_commands(
    db: Session,
    *,
    actor: User,
    robot_uid: str,
    status: str | None = None,
    action: str | None = None,
    limit: int,
    offset: int,
) -> MovementCommandListResponse:
    if status is not None and status not in MOVEMENT_STATUSES:
        raise validation_error("status", "Invalid command status")
    if action is not None and action not in MOVEMENT_ACTIONS:
        raise validation_error("action", "Invalid movement action")
    robot = robot_repo.get_robot_by_uid(db, robot_uid)
    if robot is None:
        raise AppError(404, "not_found")
    allowed = robot_service.accessible_robot_ids(db, actor)
    if allowed is not None and robot.id not in allowed:
        raise AppError(404, "not_found")
    now = utcnow()
    reconcile_scope(db, now=now, robot_ids=[robot.id])
    items, total = movement_repo.list_robot_commands(
        db,
        robot.id,
        limit=limit,
        offset=offset,
        status=status,
        action=action,
    )
    device_map = movement_repo.device_public_ids(db, [item.device_id for item in items])
    return MovementCommandListResponse(
        generated_at=now,
        robot_uid=robot.robot_uid,
        items=[
            _to_command_response(
                item,
                robot_uid=robot.robot_uid,
                device_public_id=device_map.get(item.device_id, ""),
            )
            for item in items
        ],
        total=total,
        limit=limit,
        offset=offset,
    )


def get_control_state(
    db: Session, *, actor: User, device_id: str
) -> RobotControlStateResponse:
    settings = get_settings()
    now = utcnow()
    device = _accessible_device(db, actor, device_id)
    robot = _robot_for_device(db, device)
    if robot is None:
        raise AppError(409, "device_not_associated")
    reconcile_scope(db, now=now, device_ids=[device.id])
    state = movement_repo.get_control_state(db, robot.id)
    return _to_control_state_response(
        robot=robot,
        device=device,
        state=state,
        online=device_service.is_online(device, settings, now),
        now=now,
    )


# ---------------------------------------------------------------------------
# M03 dashboard integration
# ---------------------------------------------------------------------------


@dataclass
class ControlOverviewRow:
    device: Device
    robot: Robot | None
    robot_uid: str | None
    robot_name: str | None
    state: RobotControlState | None
    online: bool
    reasons: list[str]
    active_command: MovementCommand | None


def control_overview_rows(
    db: Session,
    *,
    allowed_robot_ids: set[int] | None,
    limit: int,
    offset: int,
    now: datetime | None = None,
) -> tuple[list[ControlOverviewRow], datetime | None]:
    settings = get_settings()
    current = now or utcnow()
    if allowed_robot_ids is not None and not allowed_robot_ids:
        return [], None
    reconcile_scope(
        db,
        now=current,
        robot_ids=(
            sorted(allowed_robot_ids) if allowed_robot_ids is not None else None
        ),
    )
    rows, _total = dashboard_repo.list_devices_for_overview(
        db,
        allowed_robot_ids=allowed_robot_ids,
        limit=limit,
        offset=offset,
        status=None,
        device_type=None,
        online=None,
        search=None,
        timeout_seconds=settings.heartbeat_timeout_seconds,
        now=current,
    )
    device_ids = [device.id for device, _uid, _name in rows]
    associations = movement_repo.active_associations_by_device(db, device_ids)
    robot_internal_ids = sorted(
        {assoc.robot_id for assoc in associations.values()}
    )
    robots = robot_repo.robots_by_ids(db, robot_internal_ids)
    states = movement_repo.control_states_by_robot(db, robot_internal_ids)
    active_commands = movement_repo.list_active_movements_for_overview(
        db, device_ids
    )
    result: list[ControlOverviewRow] = []
    for device, robot_uid, robot_name in rows:
        association = associations.get(device.id)
        robot = robots.get(association.robot_id) if association else None
        state = states.get(robot.id) if robot is not None else None
        online = device_service.is_online(device, settings, current)
        result.append(
            ControlOverviewRow(
                device=device,
                robot=robot,
                robot_uid=robot_uid,
                robot_name=robot_name,
                state=state,
                online=online,
                reasons=control_block_reasons(
                    robot, device, state, online=online
                ),
                active_command=active_commands.get(device.id),
            )
        )
    last_updated = movement_repo.latest_command_updated_at(
        db, allowed_robot_ids=allowed_robot_ids
    )
    return result, last_updated
