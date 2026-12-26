"""M07 location repository: parameterized SQLAlchemy queries."""

from __future__ import annotations

from datetime import datetime
from typing import Sequence

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.location import (
    FarmBoundary,
    FarmBoundaryRevision,
    FarmZone,
    RobotLocation,
    SensorPosition,
)


def get_farm_boundary_by_user(db: Session, user_id: int) -> FarmBoundary | None:
    return db.scalars(select(FarmBoundary).where(FarmBoundary.user_id == user_id)).first()


def get_farm_boundary(db: Session, fb_id: int) -> FarmBoundary | None:
    return db.get(FarmBoundary, fb_id)


def add_farm_boundary(db: Session, fb: FarmBoundary) -> FarmBoundary:
    db.add(fb)
    db.flush()
    return fb


def add_boundary_revision(db: Session, rev: FarmBoundaryRevision) -> FarmBoundaryRevision:
    db.add(rev)
    db.flush()
    return rev


def list_boundary_revisions(db: Session, fb_id: int) -> list[FarmBoundaryRevision]:
    return list(db.scalars(
        select(FarmBoundaryRevision).where(FarmBoundaryRevision.farm_boundary_id == fb_id)
        .order_by(FarmBoundaryRevision.revision.desc())
    ).all())


def list_zones(db: Session, fb_id: int) -> list[FarmZone]:
    return list(db.scalars(
        select(FarmZone).where(FarmZone.farm_boundary_id == fb_id).order_by(FarmZone.id)
    ).all())


def get_zone(db: Session, zone_id: int) -> FarmZone | None:
    return db.get(FarmZone, zone_id)


def add_zone(db: Session, z: FarmZone) -> FarmZone:
    db.add(z)
    db.flush()
    return z


def add_robot_location(db: Session, rl: RobotLocation) -> RobotLocation:
    db.add(rl)
    db.flush()
    return rl


def get_latest_robot_location(db: Session, robot_id: int) -> RobotLocation | None:
    return db.scalars(
        select(RobotLocation).where(RobotLocation.robot_id == robot_id)
        .order_by(RobotLocation.received_at.desc(), RobotLocation.id.desc())
    ).first()


def list_robot_locations(db: Session, robot_id: int, *, limit: int, offset: int, since=None, until=None) -> tuple[list[RobotLocation], int]:
    filters = [RobotLocation.robot_id == robot_id]
    if since is not None:
        filters.append(RobotLocation.device_timestamp >= since)
    if until is not None:
        filters.append(RobotLocation.device_timestamp <= until)
    total = int(db.scalar(select(func.count(RobotLocation.id)).where(*filters)) or 0)
    items = list(db.scalars(
        select(RobotLocation).where(*filters)
        .order_by(RobotLocation.received_at.desc(), RobotLocation.id.desc())
        .limit(limit).offset(offset)
    ).all())
    return items, total


def robot_location_count(db: Session, robot_id: int) -> int:
    return int(db.scalar(select(func.count(RobotLocation.id)).where(RobotLocation.robot_id == robot_id)) or 0)


def get_sensor_position(db: Session, device_id: int) -> SensorPosition | None:
    return db.scalars(select(SensorPosition).where(SensorPosition.device_id == device_id)).first()


def list_sensor_positions_by_farm(db: Session, fb_id: int) -> list[SensorPosition]:
    return list(
        db.scalars(
            select(SensorPosition)
            .where(SensorPosition.farm_boundary_id == fb_id)
            .order_by(SensorPosition.id)
        ).all()
    )


def upsert_sensor_position(db: Session, sp: SensorPosition) -> SensorPosition:
    existing = get_sensor_position(db, sp.device_id)
    if existing is not None:
        existing.latitude = sp.latitude
        existing.longitude = sp.longitude
        existing.accuracy_meters = sp.accuracy_meters
        existing.farm_boundary_id = sp.farm_boundary_id
        existing.farm_zone_id = sp.farm_zone_id
        existing.status = sp.status
        existing.verified_at = sp.verified_at
        existing.verified_by_user_id = sp.verified_by_user_id
        db.flush()
        return existing
    db.add(sp)
    db.flush()
    return sp


def location_id_exists(db: Session, message_id: str, device_id: int) -> bool:
    return (db.scalar(select(func.count(RobotLocation.id)).where(
        RobotLocation.message_id == message_id, RobotLocation.device_id == device_id)) or 0) > 0