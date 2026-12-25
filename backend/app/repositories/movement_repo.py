"""Movement command repository: parameterized SQLAlchemy queries (M06)."""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.device import Device, RobotDeviceAssociation
from app.models.movement import (
    ACTIVE_MOVEMENT_STATUSES,
    MovementCommand,
    MovementSafetyEvent,
    RobotControlState,
)


def add_command(db: Session, command: MovementCommand) -> MovementCommand:
    db.add(command)
    db.flush()
    return command


def command_id_exists(db: Session, command_id: str) -> bool:
    return (
        db.scalar(
            select(func.count(MovementCommand.id)).where(
                MovementCommand.command_id == command_id
            )
        )
        or 0
    ) > 0


def get_command_by_command_id(
    db: Session, command_id: str
) -> MovementCommand | None:
    return db.scalars(
        select(MovementCommand).where(MovementCommand.command_id == command_id)
    ).first()


def get_command_for_device(
    db: Session, device_internal_id: int, command_id: str
) -> MovementCommand | None:
    return db.scalars(
        select(MovementCommand).where(
            MovementCommand.device_id == device_internal_id,
            MovementCommand.command_id == command_id,
        )
    ).first()


def get_command_by_request_id(
    db: Session, device_internal_id: int, request_id: str
) -> MovementCommand | None:
    return db.scalars(
        select(MovementCommand).where(
            MovementCommand.device_id == device_internal_id,
            MovementCommand.request_id == request_id,
        )
    ).first()


def list_robot_commands(
    db: Session,
    robot_id: int,
    *,
    limit: int,
    offset: int,
    status: str | None = None,
    action: str | None = None,
) -> tuple[list[MovementCommand], int]:
    filters = [MovementCommand.robot_id == robot_id]
    if status is not None:
        filters.append(MovementCommand.status == status)
    if action is not None:
        filters.append(MovementCommand.action == action)
    total = int(
        db.scalar(
            select(func.count(MovementCommand.id)).where(*filters)
        )
        or 0
    )
    items = list(
        db.scalars(
            select(MovementCommand)
            .where(*filters)
            .order_by(
                MovementCommand.created_at.desc(),
                MovementCommand.id.desc(),
            )
            .limit(limit)
            .offset(offset)
        ).all()
    )
    return items, total


def list_active_movements(
    db: Session,
    *,
    device_internal_id: int | None = None,
    robot_id: int | None = None,
) -> list[MovementCommand]:
    filters = [
        MovementCommand.status.in_(ACTIVE_MOVEMENT_STATUSES),
        MovementCommand.action.in_(("forward", "backward", "left", "right")),
    ]
    if device_internal_id is not None:
        filters.append(MovementCommand.device_id == device_internal_id)
    if robot_id is not None:
        filters.append(MovementCommand.robot_id == robot_id)
    return list(
        db.scalars(
            select(MovementCommand).where(*filters).order_by(MovementCommand.id)
        ).all()
    )


def list_open_commands(
    db: Session,
    *,
    device_ids: list[int] | None,
    robot_ids: list[int] | None,
    now: datetime,
    ack_cutoff: datetime,
    limit: int = 200,
) -> list[MovementCommand]:
    """Return accepted/dispatched commands past expiry or ACK timeout."""
    from sqlalchemy import and_, or_

    if device_ids is not None and not device_ids:
        return []
    if robot_ids is not None and not robot_ids:
        return []
    filters = [
        MovementCommand.status.in_(ACTIVE_MOVEMENT_STATUSES),
        or_(
            MovementCommand.expires_at <= now,
            and_(
                MovementCommand.dispatched_at.is_not(None),
                MovementCommand.dispatched_at <= ack_cutoff,
            ),
        ),
    ]
    if device_ids is not None:
        filters.append(MovementCommand.device_id.in_(device_ids))
    if robot_ids is not None:
        filters.append(MovementCommand.robot_id.in_(robot_ids))
    return list(
        db.scalars(
            select(MovementCommand)
            .where(*filters)
            .order_by(MovementCommand.id)
            .limit(limit)
        ).all()
    )


def list_active_movements_for_overview(
    db: Session, device_internal_ids: list[int]
) -> dict[int, MovementCommand]:
    """Newest open movement command per device for the M03 overview."""
    if not device_internal_ids:
        return {}
    rows = list(
        db.scalars(
            select(MovementCommand)
            .where(
                MovementCommand.device_id.in_(device_internal_ids),
                MovementCommand.status.in_(ACTIVE_MOVEMENT_STATUSES),
                MovementCommand.action.in_(
                    ("forward", "backward", "left", "right")
                ),
            )
            .order_by(MovementCommand.id.desc())
        ).all()
    )
    result: dict[int, MovementCommand] = {}
    for row in rows:
        result.setdefault(row.device_id, row)
    return result


def device_public_ids(
    db: Session, device_internal_ids: list[int]
) -> dict[int, str]:
    if not device_internal_ids:
        return {}
    rows = db.execute(
        select(Device.id, Device.device_id).where(
            Device.id.in_(device_internal_ids)
        )
    ).all()
    return {internal_id: public_id for internal_id, public_id in rows}


def active_associations_by_device(
    db: Session, device_internal_ids: list[int]
) -> dict[int, RobotDeviceAssociation]:
    if not device_internal_ids:
        return {}
    rows = list(
        db.scalars(
            select(RobotDeviceAssociation).where(
                RobotDeviceAssociation.device_id.in_(device_internal_ids),
                RobotDeviceAssociation.released_at.is_(None),
            )
        ).all()
    )
    return {row.device_id: row for row in rows}


def latest_command_updated_at(
    db: Session, *, allowed_robot_ids: set[int] | None
) -> datetime | None:
    if allowed_robot_ids is not None and not allowed_robot_ids:
        return None
    query = select(func.max(MovementCommand.updated_at))
    if allowed_robot_ids is not None:
        query = query.where(MovementCommand.robot_id.in_(allowed_robot_ids))
    return db.scalar(query)


# ---------------------------------------------------------------------------
# Robot control state
# ---------------------------------------------------------------------------


def get_control_state(db: Session, robot_id: int) -> RobotControlState | None:
    return db.scalars(
        select(RobotControlState).where(RobotControlState.robot_id == robot_id)
    ).first()


def add_control_state(
    db: Session, state: RobotControlState
) -> RobotControlState:
    db.add(state)
    db.flush()
    return state


def control_states_by_robot(
    db: Session, robot_ids: list[int]
) -> dict[int, RobotControlState]:
    if not robot_ids:
        return {}
    rows = list(
        db.scalars(
            select(RobotControlState).where(
                RobotControlState.robot_id.in_(robot_ids)
            )
        ).all()
    )
    return {row.robot_id: row for row in rows}


# ---------------------------------------------------------------------------
# Safety events (obstacle stop)
# ---------------------------------------------------------------------------


def add_safety_event(
    db: Session, event: MovementSafetyEvent
) -> MovementSafetyEvent:
    db.add(event)
    db.flush()
    return event
