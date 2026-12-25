"""Soil monitoring repository: parameterised SQLAlchemy queries only (M04, SEC-325)."""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import and_, func, select
from sqlalchemy.orm import Session

from app.models.device import Device, RobotDeviceAssociation
from app.models.robot import Robot
from app.models.soil import (
    CropSoilProfile,
    SoilCalibration,
    SoilReading,
    SoilThreshold,
)


# ---------------------------------------------------------------------------
# Readings
# ---------------------------------------------------------------------------


def add_reading(db: Session, reading: SoilReading) -> SoilReading:
    db.add(reading)
    db.flush()
    return reading


def get_latest_calibration(
    db: Session, device_internal_id: int
) -> SoilCalibration | None:
    return db.scalars(
        select(SoilCalibration)
        .where(SoilCalibration.device_id == device_internal_id)
        .order_by(SoilCalibration.calibrated_at.desc(), SoilCalibration.id.desc())
        .limit(1)
    ).first()


def latest_readings_by_device(
    db: Session, device_internal_ids: list[int]
) -> dict[int, SoilReading]:
    if not device_internal_ids:
        return {}
    newest = (
        select(
            SoilReading.device_id.label("device_id"),
            func.max(SoilReading.id).label("reading_id"),
        )
        .where(SoilReading.device_id.in_(device_internal_ids))
        .group_by(SoilReading.device_id)
        .subquery()
    )
    rows = db.scalars(
        select(SoilReading).join(newest, SoilReading.id == newest.c.reading_id)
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
) -> tuple[list[SoilReading], int]:
    filters = [SoilReading.device_id == device_internal_id]
    if recorded_from is not None:
        filters.append(SoilReading.recorded_at >= recorded_from)
    if recorded_to is not None:
        filters.append(SoilReading.recorded_at <= recorded_to)
    total = int(
        db.scalar(select(func.count(SoilReading.id)).where(*filters)) or 0
    )
    items = list(
        db.scalars(
            select(SoilReading)
            .where(*filters)
            .order_by(SoilReading.recorded_at.desc(), SoilReading.id.desc())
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
        select(func.max(SoilReading.received_at))
        .select_from(SoilReading)
        .join(Device, Device.id == SoilReading.device_id)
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

    Non-administrators see only devices with an active association to a robot
    assigned to them, which matches the M02/M03 object access rule.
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


# ---------------------------------------------------------------------------
# Calibration
# ---------------------------------------------------------------------------


def add_calibration(db: Session, calibration: SoilCalibration) -> SoilCalibration:
    db.add(calibration)
    db.flush()
    return calibration


# ---------------------------------------------------------------------------
# Thresholds and crop profiles
# ---------------------------------------------------------------------------


def get_device_threshold(db: Session, device_internal_id: int) -> SoilThreshold | None:
    return db.scalars(
        select(SoilThreshold).where(SoilThreshold.device_id == device_internal_id)
    ).first()


def add_device_threshold(
    db: Session, threshold: SoilThreshold
) -> SoilThreshold:
    db.add(threshold)
    db.flush()
    return threshold


def list_crop_profiles(db: Session) -> list[CropSoilProfile]:
    return list(
        db.scalars(select(CropSoilProfile).order_by(CropSoilProfile.id)).all()
    )


def get_crop_profile(db: Session, crop_code: str) -> CropSoilProfile | None:
    return db.scalars(
        select(CropSoilProfile).where(CropSoilProfile.crop_code == crop_code)
    ).first()
