"""Data integrity tests for M06 Robot Movement and Control."""

from __future__ import annotations

import os
from pathlib import Path
import sqlite3
import subprocess
import sys

import pytest
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.models.device import Device, DeviceCredential
from app.models.movement import (
    MovementCommand,
    MovementSafetyEvent,
    RobotControlState,
)
from app.models.robot import Robot
from app.models.user import User
from tests.conftest import PASSWORD, auth_headers, login

BACKEND_DIR = Path(__file__).resolve().parents[2]


def _run_alembic(database_url: str, *args: str) -> subprocess.CompletedProcess:
    env = os.environ.copy()
    env["FT_SECRET_KEY"] = "m06-migration-test-secret-key-0123456789abcdef"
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
    connection = sqlite3.connect(db_file)
    try:
        return {
            row[0]
            for row in connection.execute(
                "select name from sqlite_master where type='table'"
            ).fetchall()
        }
    finally:
        connection.close()


def test_m06_migration_upgrade_downgrade_and_reupgrade(tmp_path):
    db_file = tmp_path / "m06_migration.db"
    url = f"sqlite:///{db_file.as_posix()}"
    upgrade = _run_alembic(url, "upgrade", "head")
    assert upgrade.returncode == 0, upgrade.stderr
    tables = _tables(db_file)
    assert {"movement_commands", "robot_control_states", "movement_safety_events"} <= tables
    assert {"users", "roles", "permissions", "robots", "devices", "soil_readings", "environment_readings"} <= tables
    connection = sqlite3.connect(db_file)
    try:
        version = connection.execute(
            "select version_num from alembic_version"
        ).fetchone()[0]
        assert version == "e6f2c9a4b7d1"
        assert connection.execute("select count(*) from movement_commands").fetchone()[0] == 0
        assert connection.execute("select count(*) from robot_control_states").fetchone()[0] == 0
        assert connection.execute("select count(*) from movement_safety_events").fetchone()[0] == 0
        indexes = {
            row[0]
            for row in connection.execute(
                "select name from sqlite_master where type='index' and sql is not null"
            ).fetchall()
        }
        for name in (
            "ix_movement_commands_device_created",
            "ix_movement_commands_robot_created",
            "uq_movement_commands_active_move",
            "ix_movement_safety_events_device_received",
            "ix_movement_safety_events_received",
        ):
            assert name in indexes, name
    finally:
        connection.close()

    downgrade = _run_alembic(url, "downgrade", "d5e1b8f3a2c4")
    assert downgrade.returncode == 0, downgrade.stderr
    downgraded = _tables(db_file)
    assert not {"movement_commands", "robot_control_states", "movement_safety_events"} & downgraded
    assert {"devices", "environment_readings"} <= downgraded
    again = _run_alembic(url, "upgrade", "head")
    assert again.returncode == 0, again.stderr




def test_m06_database_constraints_and_referential_integrity(db):
    robot = Robot(robot_uid="rb-m06-constraint", name="M06 Constraint Rover")
    device_a = Device(device_id="dev-m06-constraint-a", name="M06 A")
    device_b = Device(device_id="dev-m06-constraint-b", name="M06 B")
    user = User(username="m06u", email="m06u@example.test", password_hash="x", status="active")
    db.add_all([robot, device_a, device_b, user])
    db.commit()

    from datetime import datetime, timezone

    now = datetime.now(timezone.utc)
    cmd = MovementCommand(
        command_id="cmd-m06-constraint-0001",
        robot_id=robot.id,
        device_id=device_a.id,
        requested_by_user_id=user.id,
        action="forward",
        speed_percent=50,
        duration_seconds=5,
        status="accepted",
        transport_name="not_integrated",
        expires_at=now,
    )
    db.add(cmd)
    db.commit()

    # Unique command_id.
    with pytest.raises(IntegrityError):
        db.add(MovementCommand(
            command_id="cmd-m06-constraint-0001",
            robot_id=robot.id,
            device_id=device_b.id,
            action="stop",
            status="accepted",
            transport_name="not_integrated",
            expires_at=now,
        ))
        db.commit()
    db.rollback()

    # Unique device+request_id (non-null).
    db.add(MovementCommand(
        command_id="cmd-m06-req-0001",
        robot_id=robot.id,
        device_id=device_a.id,
        action="stop",
        status="accepted",
        request_id="req-m06-0001",
        transport_name="not_integrated",
        expires_at=now,
    ))
    db.commit()
    with pytest.raises(IntegrityError):
        db.add(MovementCommand(
            command_id="cmd-m06-req-0002",
            robot_id=robot.id,
            device_id=device_a.id,
            action="stop",
            status="accepted",
            request_id="req-m06-0001",
            transport_name="not_integrated",
            expires_at=now,
        ))
        db.commit()
    db.rollback()

    # Unique device+ack_message_id.
    db.add(MovementCommand(
        command_id="cmd-m06-ack-0001",
        robot_id=robot.id,
        device_id=device_a.id,
        action="stop",
        status="accepted",
        ack_message_id="ack-m06-0001",
        transport_name="not_integrated",
        expires_at=now,
    ))
    db.commit()
    with pytest.raises(IntegrityError):
        db.add(MovementCommand(
            command_id="cmd-m06-ack-0002",
            robot_id=robot.id,
            device_id=device_a.id,
            action="stop",
            status="accepted",
            ack_message_id="ack-m06-0001",
            transport_name="not_integrated",
            expires_at=now,
        ))
        db.commit()
    db.rollback()

    # action_valid.
    with pytest.raises(IntegrityError):
        db.add(MovementCommand(
            command_id="cmd-m06-badaction",
            robot_id=robot.id,
            device_id=device_a.id,
            action="spin",
            status="accepted",
            transport_name="not_integrated",
            expires_at=now,
        ))
        db.commit()
    db.rollback()

    # status_valid.
    with pytest.raises(IntegrityError):
        db.add(MovementCommand(
            command_id="cmd-m06-badstatus",
            robot_id=robot.id,
            device_id=device_a.id,
            action="stop",
            status="bogus",
            transport_name="not_integrated",
            expires_at=now,
        ))
        db.commit()
    db.rollback()

    # speed_range (0 and 101 invalid).
    for bad_speed in (0, 101):
        with pytest.raises(IntegrityError):
            db.add(MovementCommand(
                command_id=f"cmd-m06-speed-{bad_speed}",
                robot_id=robot.id,
                device_id=device_a.id,
                action="forward",
                speed_percent=bad_speed,
                duration_seconds=5,
                status="accepted",
                transport_name="not_integrated",
                expires_at=now,
            ))
            db.commit()
        db.rollback()

    # duration_range.
    for bad_dur in (0, 301):
        with pytest.raises(IntegrityError):
            db.add(MovementCommand(
                command_id=f"cmd-m06-dur-{bad_dur}",
                robot_id=robot.id,
                device_id=device_a.id,
                action="forward",
                speed_percent=50,
                duration_seconds=bad_dur,
                status="accepted",
                transport_name="not_integrated",
                expires_at=now,
            ))
            db.commit()
        db.rollback()

    # action_parameters_valid: move requires params, stop requires null.
    with pytest.raises(IntegrityError):
        db.add(MovementCommand(
            command_id="cmd-m06-move-noparams",
            robot_id=robot.id,
            device_id=device_a.id,
            action="forward",
            speed_percent=None,
            duration_seconds=None,
            status="accepted",
            transport_name="not_integrated",
            expires_at=now,
        ))
        db.commit()
    db.rollback()
    with pytest.raises(IntegrityError):
        db.add(MovementCommand(
            command_id="cmd-m06-stop-withparams",
            robot_id=robot.id,
            device_id=device_a.id,
            action="stop",
            speed_percent=50,
            duration_seconds=5,
            status="accepted",
            transport_name="not_integrated",
            expires_at=now,
        ))
        db.commit()
    db.rollback()

    # FK cascade: robot/device delete cascades.
    # control state unique per robot.
    state = RobotControlState(robot_id=robot.id)
    db.add(state)
    db.commit()
    with pytest.raises(IntegrityError):
        db.add(RobotControlState(robot_id=robot.id))
        db.commit()
    db.rollback()

    # safety event unique device+message and event_type_valid.
    event = MovementSafetyEvent(
        device_id=device_a.id,
        message_id="msg-m06-event-0001",
        schema_version="1",
        event_type="obstacle_stop",
        recorded_at=now,
        received_at=now,
    )
    db.add(event)
    db.commit()
    with pytest.raises(IntegrityError):
        db.add(MovementSafetyEvent(
            device_id=device_a.id,
            message_id="msg-m06-event-0001",
            schema_version="1",
            event_type="obstacle_clear",
            recorded_at=now,
            received_at=now,
        ))
        db.commit()
    db.rollback()
    with pytest.raises(IntegrityError):
        db.add(MovementSafetyEvent(
            device_id=device_a.id,
            message_id="msg-m06-event-0002",
            schema_version="1",
            event_type="bogus",
            recorded_at=now,
            received_at=now,
        ))
        db.commit()
    db.rollback()

    # FK cascade movement_commands on device delete.
    db.delete(device_a)
    db.commit()
    assert db.scalars(select(MovementCommand).where(MovementCommand.device_id == device_a.id)).all() == []
    assert db.scalars(select(MovementSafetyEvent).where(MovementSafetyEvent.device_id == device_a.id)).all() == []

    # control state cascade on robot delete.
    db.delete(robot)
    db.commit()
    assert db.scalars(select(RobotControlState).where(RobotControlState.robot_id == robot.id)).all() == []

