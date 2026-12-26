"""Data integrity tests for M07 GPS tracking and farm mapping."""

from __future__ import annotations

import os
import sqlite3
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

import pytest
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.models.device import Device
from app.models.location import (
    FarmBoundary,
    FarmBoundaryRevision,
    FarmZone,
    RobotLocation,
    SensorPosition,
)
from app.models.robot import Robot
from app.models.user import User

BACKEND_DIR = Path(__file__).resolve().parents[2]


def _run_alembic(database_url: str, *args: str) -> subprocess.CompletedProcess:
    env = os.environ.copy()
    env["FT_SECRET_KEY"] = "m07-migration-test-secret-key-0123456789abcdef"
    env["FT_DATABASE_URL"] = database_url
    return subprocess.run(
        [sys.executable, "-m", "alembic", *args],
        cwd=BACKEND_DIR,
        env=env,
        capture_output=True,
        text=True,
        timeout=60,
    )


def _tables(db_file: Path) -> set[str]:
    conn = sqlite3.connect(db_file)
    try:
        return {
            row[0]
            for row in conn.execute("select name from sqlite_master where type='table'").fetchall()
        }
    finally:
        conn.close()


def test_m07_migration_upgrade_downgrade_and_reupgrade(tmp_path):
    db_file = tmp_path / "m07_migration.db"
    url = f"sqlite:///{db_file.as_posix()}"

    up = _run_alembic(url, "upgrade", "head")
    assert up.returncode == 0, up.stderr
    m07_tables = {
        "farm_boundaries",
        "farm_boundary_revisions",
        "farm_zones",
        "robot_locations",
        "sensor_positions",
    }
    assert m07_tables <= _tables(db_file)

    conn = sqlite3.connect(db_file)
    try:
        version = conn.execute("select version_num from alembic_version").fetchone()[0]
        assert version == "a8b4c2d9e1f3"
        indexes = {
            row[0]
            for row in conn.execute(
                "select name from sqlite_master where type='index' and sql is not null"
            ).fetchall()
        }
        for name in (
            "ix_farm_boundaries_user_id",
            "ix_farm_boundary_revisions_farm_boundary_id",
            "ix_farm_zones_farm_boundary_id",
            "ix_robot_locations_robot_received",
            "ix_robot_locations_received",
            "ix_sensor_positions_device_id",
        ):
            assert name in indexes, name
    finally:
        conn.close()

    down = _run_alembic(url, "downgrade", "e6f2c9a4b7d1")
    assert down.returncode == 0, down.stderr
    assert not (m07_tables & _tables(db_file))
    assert {"movement_commands", "robot_control_states"} <= _tables(db_file)

    reup = _run_alembic(url, "upgrade", "head")
    assert reup.returncode == 0, reup.stderr
    assert m07_tables <= _tables(db_file)


def test_m07_database_constraints_and_cascades(db):
    user = User(username="m07u", email="m07u@example.test", password_hash="x", status="active")
    robot = Robot(robot_uid="rb-m07-c", name="M07 Rover")
    device = Device(device_id="dev-m07-c", name="M07 Dev")
    db.add_all([user, robot, device])
    db.commit()

    fb = FarmBoundary(
        user_id=user.id,
        farm_name="Constraint Farm",
        boundary_json="[]",
        area_sqm=100.0,
        area_acres=100.0 / 4046.8564224,
        status="draft",
        revision=1,
    )
    db.add(fb)
    db.commit()

    # One boundary per user.
    with pytest.raises(IntegrityError):
        db.add(FarmBoundary(user_id=user.id, farm_name="Dup", boundary_json="[]", area_sqm=10.0, status="draft"))
        db.commit()
    db.rollback()

    # Positive area check & valid status check.
    user2 = User(username="m07u2", email="m07u2@example.test", password_hash="x", status="active")
    db.add(user2)
    db.commit()
    with pytest.raises(IntegrityError):
        db.add(FarmBoundary(user_id=user2.id, farm_name="Neg", boundary_json="[]", area_sqm=-1.0, status="draft"))
        db.commit()
    db.rollback()
    with pytest.raises(IntegrityError):
        db.add(FarmBoundary(user_id=user2.id, farm_name="BadStatus", boundary_json="[]", area_sqm=10.0, status="bogus"))
        db.commit()
    db.rollback()

    # Revisions unique per (boundary, revision).
    db.add(FarmBoundaryRevision(farm_boundary_id=fb.id, revision=1, boundary_json="[]", status="draft"))
    db.commit()
    with pytest.raises(IntegrityError):
        db.add(FarmBoundaryRevision(farm_boundary_id=fb.id, revision=1, boundary_json="[]", status="draft"))
        db.commit()
    db.rollback()

    # Zone unique name per boundary & valid status.
    zone = FarmZone(farm_boundary_id=fb.id, name="North", boundary_json="[]", area_sqm=25.0, status="active")
    db.add(zone)
    db.commit()
    with pytest.raises(IntegrityError):
        db.add(FarmZone(farm_boundary_id=fb.id, name="North", boundary_json="[]", area_sqm=10.0, status="active"))
        db.commit()
    db.rollback()
    with pytest.raises(IntegrityError):
        db.add(FarmZone(farm_boundary_id=fb.id, name="South", boundary_json="[]", area_sqm=10.0, status="deleted"))
        db.commit()
    db.rollback()

    # Robot location unique (device, message_id) and lat/lon bounds.
    now = datetime.now(timezone.utc)
    rl = RobotLocation(
        robot_id=robot.id,
        device_id=device.id,
        message_id="msg-m07-c-001",
        schema_version="1",
        latitude=13.0,
        longitude=100.0,
        device_timestamp=now,
        received_at=now,
    )
    db.add(rl)
    db.commit()
    with pytest.raises(IntegrityError):
        db.add(RobotLocation(
            robot_id=robot.id, device_id=device.id, message_id="msg-m07-c-001",
            schema_version="1", latitude=13.0, longitude=100.0,
            device_timestamp=now, received_at=now,
        ))
        db.commit()
    db.rollback()
    with pytest.raises(IntegrityError):
        db.add(RobotLocation(
            robot_id=robot.id, device_id=device.id, message_id="msg-m07-c-lat",
            schema_version="1", latitude=95.0, longitude=100.0,
            device_timestamp=now, received_at=now,
        ))
        db.commit()
    db.rollback()
    with pytest.raises(IntegrityError):
        db.add(RobotLocation(
            robot_id=robot.id, device_id=device.id, message_id="msg-m07-c-lon",
            schema_version="1", latitude=13.0, longitude=190.0,
            device_timestamp=now, received_at=now,
        ))
        db.commit()
    db.rollback()

    # Sensor position unique per device and lat/lon/status checks.
    sp = SensorPosition(
        device_id=device.id,
        farm_boundary_id=fb.id,
        farm_zone_id=zone.id,
        latitude=13.0,
        longitude=100.0,
        status="draft",
    )
    db.add(sp)
    db.commit()
    with pytest.raises(IntegrityError):
        db.add(SensorPosition(device_id=device.id, latitude=13.0, longitude=100.0, status="draft"))
        db.commit()
    db.rollback()

    # Deleting farm boundary cascades zones/revisions and nulls sensor_position FKs.
    db.delete(fb)
    db.commit()
    assert db.scalars(select(FarmZone).where(FarmZone.farm_boundary_id == fb.id)).all() == []
    assert db.scalars(select(FarmBoundaryRevision).where(FarmBoundaryRevision.farm_boundary_id == fb.id)).all() == []
    sp_after = db.get(SensorPosition, sp.id)
    assert sp_after is not None
    assert sp_after.farm_boundary_id is None
    assert sp_after.farm_zone_id is None

    # Deleting device cascades robot_locations and sensor_positions.
    db.delete(device)
    db.commit()
    assert db.scalars(select(RobotLocation).where(RobotLocation.device_id == device.id)).all() == []
    assert db.scalars(select(SensorPosition).where(SensorPosition.device_id == device.id)).all() == []
