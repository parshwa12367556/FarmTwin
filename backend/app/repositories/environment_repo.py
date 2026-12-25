"""Environmental monitoring repository: parameterized SQLAlchemy queries (M05)."""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import and_, func, select
from sqlalchemy.orm import Session

from app.models.device import Device, RobotDeviceAssociation
from app.models.environment import EnvironmentReading, EnvironmentThreshold
from app.models.robot import Robot


def add_reading(db: Session, reading: EnvironmentReading) -> EnvironmentReading:
    db.add(reading)
    db.flush()
    return reading


def latest_readings_by_device(
    db: Session, device_internal_ids: list[int]
) -> dict[int, EnvironmentReading]:
    if not device_internal_ids:
        return {}
    newest = (
        select(
            EnvironmentReading.device_id.label("device_id"),
            func.max(EnvironmentReading.id).label("reading_id"),
        )
        .where(EnvironmentReading.device_id.in_(device_internal_ids))
        .group_by(EnvironmentReading.device_id)
        .subquery()
    )
    rows = db.scalars(
        select(EnvironmentReading).join(
            newest, EnvironmentReading.id == newest.c.reading_id
        )
    ).all()
    return {row.device_id: row for row in rows}


def list_device_readings(
    db: Session,
    device_internal_id: int,
    *,
    limit: int,
    offset: int,
    recorded_from: datetime | None = None,
    recorded_to: datetime | None = None,
) -> tuple[list[EnvironmentReading], int]:
    filters = [EnvironmentReading.device_id == device_internal_id]
    if recorded_from is not None:
        filters.append(EnvironmentReading.recorded_at >= recorded_from)
    if recorded_to is not None:
        filters.append(EnvironmentReading.recorded_at <= recorded_to)
    total = int(
        db.scalar(select(func.count(EnvironmentReading.id)).where(*filters)) or 0
    )
    items = list(
        db.scalars(
            select(EnvironmentReading)
            .where(*filters)
            .order_by(
                EnvironmentReading.recorded_at.desc(),
                EnvironmentReading.id.desc(),
            )
            .limit(limit)
            .offset(offset)
        ).all()
    )
    return items, total


def robot_uids_by_device(
    db: Session, device_internal_ids: list[int]
) -> dict[int, str]:
    if not device_internal_ids:
        return {}
    rows = db.execute(
        select(RobotDeviceAssociation.device_id, Robot.robot_uid)
        .join(Robot, Robot.id == RobotDeviceAssociation.robot_id)
        .where(
            RobotDeviceAssociation.device_id.in_(device_internal_ids),
            RobotDeviceAssociation.released_at.is_(None),
        )
    ).all()
    return {device_id: robot_uid for device_id, robot_uid in rows}


def latest_received_at(
    db: Session,
    *,
    allowed_robot_ids: set[int] | None,
) -> datetime | None:
    if allowed_robot_ids is not None and not allowed_robot_ids:
        return None
    query = (
        select(func.max(EnvironmentReading.received_at))
        .select_from(EnvironmentReading)
        .join(Device, Device.id == EnvironmentReading.device_id)
    )
    if allowed_robot_ids is not None:
        active_association = and_(
            RobotDeviceAssociation.device_id == Device.id,
            RobotDeviceAssociation.released_at.is_(None),
        )
        query = query.join(
            RobotDeviceAssociation, active_association
        ).where(RobotDeviceAssociation.robot_id.in_(allowed_robot_ids))
    return db.scalar(query)


def list_devices_for_latest(
    db: Session,
    *,
    allowed_robot_ids: set[int] | None,
    limit: int,
    offset: int,
) -> tuple[list[Device], int]:
    """Return accessible devices for the latest-readings list.

    Non-administrators see devices with an active association to a robot
    assigned to them, matching the M02/M03/M04 object access rule.
    """
    if allowed_robot_ids is not None and not allowed_robot_ids:
        return [], 0
    active_association = and_(
        RobotDeviceAssociation.device_id == Device.id,
        RobotDeviceAssociation.released_at.is_(None),
    )
    query = select(Device)
    count_query = select(func.count(Device.id)).select_from(Device)
    if allowed_robot_ids is not None:
        query = query.join(RobotDeviceAssociation, active_association).where(
            RobotDeviceAssociation.robot_id.in_(allowed_robot_ids)
        )
        count_query = count_query.join(
            RobotDeviceAssociation, active_association
        ).where(RobotDeviceAssociation.robot_id.in_(allowed_robot_ids))
    total = int(db.scalar(count_query) or 0)
    items = list(
        db.scalars(query.order_by(Device.id).limit(limit).offset(offset))
        .unique()
        .all()
    )
    return items, total


def get_device_threshold(
    db: Session, device_internal_id: int
) -> EnvironmentThreshold | None:
    return db.scalars(
        select(EnvironmentThreshold).where(
            EnvironmentThreshold.device_id == device_internal_id
        )
    ).first()


def add_device_threshold(
    db: Session, threshold: EnvironmentThreshold
) -> EnvironmentThreshold:
    db.add(threshold)
    db.flush()
    return threshold
