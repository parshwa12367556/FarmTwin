"""Device, credential, association and heartbeat repository (M02, SEC-325)."""

from __future__ import annotations

from datetime import datetime, timedelta

from sqlalchemy import and_, func, or_, select
from sqlalchemy.orm import Session

from app.database.base import utcnow
from app.models.device import (
    Device,
    DeviceCredential,
    DeviceHeartbeatHistory,
    RobotDeviceAssociation,
)
from app.models.robot import Robot


def get_device(db: Session, internal_id: int) -> Device | None:
    return db.get(Device, internal_id)


def get_devices_by_ids(db: Session, internal_ids: set[int]) -> dict[int, Device]:
    if not internal_ids:
        return {}
    rows = db.scalars(select(Device).where(Device.id.in_(internal_ids))).all()
    return {device.id: device for device in rows}


def get_device_by_public_id(db: Session, device_id: str) -> Device | None:
    return db.scalars(select(Device).where(Device.device_id == device_id)).first()


def device_id_exists(db: Session, device_id: str) -> bool:
    return (
        db.scalar(select(func.count(Device.id)).where(Device.device_id == device_id))
        > 0
    )


def list_devices(
    db: Session,
    *,
    limit: int,
    offset: int,
    robot_uid: str | None = None,
    status: str | None = None,
    device_type: str | None = None,
    online: bool | None = None,
    search: str | None = None,
    timeout_seconds: int = 15,
    allowed_robot_ids: set[int] | None = None,
) -> tuple[list[Device], int]:
    if allowed_robot_ids is not None and not allowed_robot_ids:
        return [], 0
    active_assoc_on = and_(
        RobotDeviceAssociation.device_id == Device.id,
        RobotDeviceAssociation.released_at.is_(None),
    )
    query = select(Device).outerjoin(RobotDeviceAssociation, active_assoc_on)
    count_query = (
        select(func.count(Device.id))
        .select_from(Device)
        .outerjoin(RobotDeviceAssociation, active_assoc_on)
    )
    needs_robot_join = robot_uid is not None or allowed_robot_ids is not None
    if needs_robot_join:
        robot_on = Robot.id == RobotDeviceAssociation.robot_id
        query = query.join(Robot, robot_on)
        count_query = count_query.join(Robot, robot_on)
    if robot_uid:
        query = query.where(Robot.robot_uid == robot_uid)
        count_query = count_query.where(Robot.robot_uid == robot_uid)
    if allowed_robot_ids is not None:
        query = query.where(RobotDeviceAssociation.robot_id.in_(allowed_robot_ids))
        count_query = count_query.where(
            RobotDeviceAssociation.robot_id.in_(allowed_robot_ids)
        )
    if status:
        query = query.where(Device.status == status)
        count_query = count_query.where(Device.status == status)
    if device_type:
        query = query.where(Device.device_type == device_type)
        count_query = count_query.where(Device.device_type == device_type)
    if search:
        pattern = f"%{search}%"
        condition = Device.name.like(pattern) | Device.device_id.like(pattern)
        query = query.where(condition)
        count_query = count_query.where(condition)
    if online is not None:
        threshold = utcnow() - timedelta(seconds=timeout_seconds)
        online_condition = and_(
            Device.status == "active",
            Device.last_seen_at.is_not(None),
            Device.last_seen_at >= threshold,
        )
        offline_condition = or_(
            Device.status != "active",
            Device.last_seen_at.is_(None),
            Device.last_seen_at < threshold,
        )
        condition = online_condition if online else offline_condition
        query = query.where(condition)
        count_query = count_query.where(condition)
    total = db.scalar(count_query) or 0
    items = list(
        db.scalars(query.order_by(Device.id).limit(limit).offset(offset)).unique().all()
    )
    return items, total


def add_device(db: Session, device: Device) -> Device:
    db.add(device)
    db.flush()
    return device


# ---------------------------------------------------------------------------
# Credentials
# ---------------------------------------------------------------------------


def get_active_credential(db: Session, device_internal_id: int) -> DeviceCredential | None:
    return db.scalars(
        select(DeviceCredential).where(
            DeviceCredential.device_id == device_internal_id,
            DeviceCredential.revoked_at.is_(None),
        )
    ).first()


def list_credentials(db: Session, device_internal_id: int) -> list[DeviceCredential]:
    return list(
        db.scalars(
            select(DeviceCredential)
            .where(DeviceCredential.device_id == device_internal_id)
            .order_by(DeviceCredential.id.desc())
        ).all()
    )


def add_credential(db: Session, credential: DeviceCredential) -> DeviceCredential:
    db.add(credential)
    db.flush()
    return credential


def revoke_active_credentials(
    db: Session,
    device_internal_id: int,
    *,
    reason: str,
    revoked_by_user_id: int | None,
    now: datetime | None = None,
) -> int:
    changed_at = now or utcnow()
    credentials = list(
        db.scalars(
            select(DeviceCredential).where(
                DeviceCredential.device_id == device_internal_id,
                DeviceCredential.revoked_at.is_(None),
            )
        ).all()
    )
    for credential in credentials:
        credential.revoked_at = changed_at
        credential.revoked_reason = reason
        credential.revoked_by_user_id = revoked_by_user_id
    db.flush()
    return len(credentials)


# ---------------------------------------------------------------------------
# Robot-device associations
# ---------------------------------------------------------------------------


def get_active_association_for_device(
    db: Session, device_internal_id: int
) -> RobotDeviceAssociation | None:
    return db.scalars(
        select(RobotDeviceAssociation).where(
            RobotDeviceAssociation.device_id == device_internal_id,
            RobotDeviceAssociation.released_at.is_(None),
        )
    ).first()


def list_associations_for_device(
    db: Session, device_internal_id: int, *, limit: int, offset: int
) -> tuple[list[RobotDeviceAssociation], int]:
    total = (
        db.scalar(
            select(func.count(RobotDeviceAssociation.id)).where(
                RobotDeviceAssociation.device_id == device_internal_id
            )
        )
        or 0
    )
    items = list(
        db.scalars(
            select(RobotDeviceAssociation)
            .where(RobotDeviceAssociation.device_id == device_internal_id)
            .order_by(RobotDeviceAssociation.id.desc())
            .limit(limit)
            .offset(offset)
        ).all()
    )
    return items, total


def list_associations_for_robot(
    db: Session, robot_id: int, *, limit: int, offset: int
) -> tuple[list[RobotDeviceAssociation], int]:
    total = (
        db.scalar(
            select(func.count(RobotDeviceAssociation.id)).where(
                RobotDeviceAssociation.robot_id == robot_id
            )
        )
        or 0
    )
    items = list(
        db.scalars(
            select(RobotDeviceAssociation)
            .where(RobotDeviceAssociation.robot_id == robot_id)
            .order_by(RobotDeviceAssociation.id.desc())
            .limit(limit)
            .offset(offset)
        ).all()
    )
    return items, total


def add_association(
    db: Session, association: RobotDeviceAssociation
) -> RobotDeviceAssociation:
    db.add(association)
    db.flush()
    return association


def release_active_association(
    db: Session,
    association: RobotDeviceAssociation,
    *,
    reason: str,
    now: datetime | None = None,
) -> RobotDeviceAssociation:
    if association.released_at is None:
        association.released_at = now or utcnow()
        association.release_reason = reason
    db.flush()
    return association


def release_active_associations_for_robot(
    db: Session, robot_id: int, *, reason: str, now: datetime | None = None
) -> list[RobotDeviceAssociation]:
    rows = list(
        db.scalars(
            select(RobotDeviceAssociation).where(
                RobotDeviceAssociation.robot_id == robot_id,
                RobotDeviceAssociation.released_at.is_(None),
            )
        ).all()
    )
    changed_at = now or utcnow()
    for association in rows:
        association.released_at = changed_at
        association.release_reason = reason
    db.flush()
    return rows


# ---------------------------------------------------------------------------
# Heartbeat history
# ---------------------------------------------------------------------------


def add_heartbeat(
    db: Session, heartbeat: DeviceHeartbeatHistory
) -> DeviceHeartbeatHistory:
    db.add(heartbeat)
    db.flush()
    return heartbeat


def list_heartbeats(
    db: Session, device_internal_id: int, *, limit: int, offset: int
) -> tuple[list[DeviceHeartbeatHistory], int]:
    total = (
        db.scalar(
            select(func.count(DeviceHeartbeatHistory.id)).where(
                DeviceHeartbeatHistory.device_id == device_internal_id
            )
        )
        or 0
    )
    items = list(
        db.scalars(
            select(DeviceHeartbeatHistory)
            .where(DeviceHeartbeatHistory.device_id == device_internal_id)
            .order_by(DeviceHeartbeatHistory.id.desc())
            .limit(limit)
            .offset(offset)
        ).all()
    )
    return items, total
