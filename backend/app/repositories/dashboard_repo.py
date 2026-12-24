"""Read-only aggregate queries for the M03 Main Dashboard (SEC-325).

All queries use SQLAlchemy expressions with bound parameters. No table is
created or changed by M03. Scope filters always limit rows to the robots and
devices the authenticated user may access.
"""

from __future__ import annotations

from datetime import datetime, timedelta

from sqlalchemy import and_, case, func, or_, select
from sqlalchemy.orm import Session

from app.models.device import Device, RobotDeviceAssociation
from app.models.robot import Robot


def online_threshold(timeout_seconds: int, now: datetime) -> datetime:
    return now - timedelta(seconds=timeout_seconds)


def _online_device_condition(cutoff: datetime):
    return and_(
        Device.status == "active",
        Device.last_seen_at.is_not(None),
        Device.last_seen_at >= cutoff,
    )


def robot_counts(
    db: Session,
    *,
    allowed_robot_ids: set[int] | None,
    timeout_seconds: int,
    now: datetime,
) -> dict:
    cutoff = online_threshold(timeout_seconds, now)
    filters = []
    if allowed_robot_ids is not None:
        if not allowed_robot_ids:
            return {
                "total": 0,
                "active": 0,
                "inactive": 0,
                "online": 0,
                "last_updated": None,
            }
        filters.append(Robot.id.in_(allowed_robot_ids))

    row = db.execute(
        select(
            func.count(Robot.id),
            func.coalesce(func.sum(case((Robot.status == "active", 1), else_=0)), 0),
            func.max(Robot.updated_at),
        ).where(*filters)
    ).one()
    total = int(row[0] or 0)
    active = int(row[1] or 0)
    last_updated = row[2]

    online_query = (
        select(func.count(func.distinct(Robot.id)))
        .select_from(Robot)
        .join(
            RobotDeviceAssociation,
            and_(
                RobotDeviceAssociation.robot_id == Robot.id,
                RobotDeviceAssociation.released_at.is_(None),
            ),
        )
        .join(Device, Device.id == RobotDeviceAssociation.device_id)
        .where(
            Robot.status == "active",
            _online_device_condition(cutoff),
            *filters,
        )
    )
    online = int(db.scalar(online_query) or 0)
    return {
        "total": total,
        "active": active,
        "inactive": total - active,
        "online": online,
        "last_updated": last_updated,
    }


def device_counts(
    db: Session,
    *,
    allowed_robot_ids: set[int] | None,
    timeout_seconds: int,
    now: datetime,
) -> dict:
    cutoff = online_threshold(timeout_seconds, now)
    if allowed_robot_ids is not None and not allowed_robot_ids:
        return {
            "total": 0,
            "active": 0,
            "inactive": 0,
            "online": 0,
            "last_heartbeat_at": None,
            "last_updated": None,
        }

    query = (
        select(
            func.count(Device.id),
            func.coalesce(func.sum(case((Device.status == "active", 1), else_=0)), 0),
            func.coalesce(
                func.sum(case((_online_device_condition(cutoff), 1), else_=0)), 0
            ),
            func.max(Device.last_seen_at),
            func.max(Device.updated_at),
        )
        .select_from(Device)
    )
    if allowed_robot_ids is not None:
        query = query.join(
            RobotDeviceAssociation,
            and_(
                RobotDeviceAssociation.device_id == Device.id,
                RobotDeviceAssociation.released_at.is_(None),
            ),
        ).where(RobotDeviceAssociation.robot_id.in_(allowed_robot_ids))
    row = db.execute(query).one()
    total = int(row[0] or 0)
    active = int(row[1] or 0)
    online = int(row[2] or 0)
    return {
        "total": total,
        "active": active,
        "inactive": total - active,
        "online": online,
        "last_heartbeat_at": row[3],
        "last_updated": row[4],
    }


def active_devices_by_robot(
    db: Session, robot_ids: list[int]
) -> dict[int, list[Device]]:
    if not robot_ids:
        return {}
    rows = db.execute(
        select(RobotDeviceAssociation.robot_id, Device)
        .join(Device, Device.id == RobotDeviceAssociation.device_id)
        .where(
            RobotDeviceAssociation.robot_id.in_(robot_ids),
            RobotDeviceAssociation.released_at.is_(None),
        )
        .order_by(Device.id)
    ).all()
    result: dict[int, list[Device]] = {robot_id: [] for robot_id in robot_ids}
    for robot_id, device in rows:
        result.setdefault(robot_id, []).append(device)
    return result


def list_devices_for_overview(
    db: Session,
    *,
    allowed_robot_ids: set[int] | None,
    limit: int,
    offset: int,
    status: str | None,
    device_type: str | None,
    online: bool | None,
    search: str | None,
    timeout_seconds: int,
    now: datetime,
) -> tuple[list[tuple[Device, str | None, str | None]], int]:
    if allowed_robot_ids is not None and not allowed_robot_ids:
        return [], 0
    active_association = and_(
        RobotDeviceAssociation.device_id == Device.id,
        RobotDeviceAssociation.released_at.is_(None),
    )
    filters = []
    if allowed_robot_ids is not None:
        filters.append(RobotDeviceAssociation.robot_id.in_(allowed_robot_ids))
    if status:
        filters.append(Device.status == status)
    if device_type:
        filters.append(Device.device_type == device_type)
    if search:
        pattern = f"%{search}%"
        filters.append(Device.name.like(pattern) | Device.device_id.like(pattern))
    if online is not None:
        cutoff = online_threshold(timeout_seconds, now)
        online_condition = _online_device_condition(cutoff)
        if online:
            filters.append(online_condition)
        else:
            filters.append(~online_condition)

    base = (
        select(Device, Robot.robot_uid, Robot.name)
        .select_from(Device)
        .outerjoin(RobotDeviceAssociation, active_association)
        .outerjoin(Robot, Robot.id == RobotDeviceAssociation.robot_id)
        .where(*filters)
    )
    count_query = select(func.count(Device.id)).select_from(Device)
    if allowed_robot_ids is not None:
        count_query = count_query.join(RobotDeviceAssociation, active_association)
    else:
        count_query = count_query.outerjoin(RobotDeviceAssociation, active_association)
    count_query = count_query.where(*filters)
    total = int(db.scalar(count_query) or 0)
    rows = db.execute(
        base.order_by(Device.id).limit(limit).offset(offset)
    ).all()
    items = [(row[0], row[1], row[2]) for row in rows]
    return items, total


def accessible_robot_uids(
    db: Session, allowed_robot_ids: set[int] | None
) -> list[str]:
    if allowed_robot_ids is None:
        return list(db.scalars(select(Robot.robot_uid).order_by(Robot.id)).all())
    if not allowed_robot_ids:
        return []
    return list(
        db.scalars(
            select(Robot.robot_uid)
            .where(Robot.id.in_(allowed_robot_ids))
            .order_by(Robot.id)
        ).all()
    )


def accessible_device_ids(
    db: Session, allowed_robot_ids: set[int] | None
) -> list[str]:
    query = (
        select(Device.device_id)
        .join(
            RobotDeviceAssociation,
            and_(
                RobotDeviceAssociation.device_id == Device.id,
                RobotDeviceAssociation.released_at.is_(None),
            ),
        )
        .order_by(Device.id)
    )
    if allowed_robot_ids is not None:
        if not allowed_robot_ids:
            return []
        query = query.where(RobotDeviceAssociation.robot_id.in_(allowed_robot_ids))
    return list(db.scalars(query).all())
