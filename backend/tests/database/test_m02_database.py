"""Database tests for M02: migration, constraints, rollback and concurrent heartbeat."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
import os
from pathlib import Path
import sqlite3
import subprocess
import sys

import pytest
from sqlalchemy import delete as sa_delete
from sqlalchemy import select, text
from sqlalchemy.exc import IntegrityError

from app.core.device_security import hash_device_secret
from app.core.exceptions import AppError
from app.core.rate_limit import (
    device_auth_rate_limiter,
    device_heartbeat_rate_limiter,
)
from app.models.device import (
    Device,
    DeviceCredential,
    DeviceHeartbeatHistory,
    RobotDeviceAssociation,
)
from app.models.robot import Robot, RobotUserAssignment
from app.models.user import User
from tests.conftest import PASSWORD

BACKEND_DIR = Path(__file__).resolve().parents[2]
SECRET = "device-secret-for-concurrency-tests-0123456789"


def _run_alembic(database_url: str, *args: str) -> subprocess.CompletedProcess:
    env = os.environ.copy()
    env["FT_SECRET_KEY"] = "migration-test-secret-key-0123456789abcdef"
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


def test_m02_migration_upgrade_downgrade_to_m01_and_reupgrade(tmp_path):
    db_file = tmp_path / "m02_migration.db"
    url = f"sqlite:///{db_file.as_posix()}"
    upgrade = _run_alembic(url, "upgrade", "head")
    assert upgrade.returncode == 0, upgrade.stderr
    tables = _tables(db_file)
    assert {
        "robots",
        "devices",
        "robot_user_assignments",
        "robot_device_associations",
        "device_credentials",
        "device_heartbeat_history",
    } <= tables
    # M01 permissions remain unchanged by M02.
    connection = sqlite3.connect(db_file)
    try:
        assert connection.execute("select count(*) from permissions").fetchone()[0] == 20
        assert connection.execute("select count(*) from role_permissions").fetchone()[0] == 32
        indexes = {
            row[0]: row[1]
            for row in connection.execute(
                "select name, sql from sqlite_master where type='index' and sql is not null"
            ).fetchall()
        }
        for name in (
            "uq_robot_device_assoc_active_device",
            "uq_device_credentials_active_device",
            "uq_robot_user_assignments_active",
        ):
            assert name in indexes
            assert "WHERE" in indexes[name].upper()
    finally:
        connection.close()

    downgrade = _run_alembic(url, "downgrade", "ef0620edcd78")
    assert downgrade.returncode == 0, downgrade.stderr
    downgraded = _tables(db_file)
    assert not {
        "robots",
        "devices",
        "robot_user_assignments",
        "robot_device_associations",
        "device_credentials",
        "device_heartbeat_history",
    } & downgraded
    assert {"users", "roles", "permissions", "auth_audit_events"} <= downgraded
    again = _run_alembic(url, "upgrade", "head")
    assert again.returncode == 0, again.stderr


def test_m02_constraints_partial_indexes_and_referential_integrity(db):
    robot_a = Robot(robot_uid="rb-constraint-a", name="A")
    robot_b = Robot(robot_uid="rb-constraint-b", name="B")
    device_a = Device(device_id="dev-constraint-a", name="Device A")
    device_b = Device(device_id="dev-constraint-b", name="Device B")
    db.add_all([robot_a, robot_b, device_a, device_b])
    db.commit()

    with pytest.raises(IntegrityError):
        db.add(Robot(robot_uid="rb-constraint-a", name="Duplicate"))
        db.commit()
    db.rollback()

    with pytest.raises(IntegrityError):
        db.add(Device(device_id="dev-constraint-a", name="Duplicate"))
        db.commit()
    db.rollback()

    with pytest.raises(IntegrityError):
        db.add(
            RobotUserAssignment(
                robot_id=999999,
                user_id=1,
                assigned_by_user_id=None,
            )
        )
        db.commit()
    db.rollback()

    # One active association per device; released rows keep history.
    first = RobotDeviceAssociation(robot_id=robot_a.id, device_id=device_a.id)
    db.add(first)
    db.commit()
    with pytest.raises(IntegrityError):
        db.add(RobotDeviceAssociation(robot_id=robot_b.id, device_id=device_a.id))
        db.commit()
    db.rollback()
    from app.database.base import utcnow

    first.released_at = utcnow()
    first.release_reason = "test_release"
    db.commit()
    second = RobotDeviceAssociation(robot_id=robot_b.id, device_id=device_a.id)
    db.add(second)
    db.commit()

    # One active credential per device; revoked rows keep history.
    cred_one = DeviceCredential(
        device_id=device_b.id, secret_hash=hash_device_secret("secret-one")
    )
    db.add(cred_one)
    db.commit()
    with pytest.raises(IntegrityError):
        db.add(
            DeviceCredential(
                device_id=device_b.id, secret_hash=hash_device_secret("secret-two")
            )
        )
        db.commit()
    db.rollback()
    cred_one.revoked_at = utcnow()
    cred_one.revoked_reason = "test_rotation"
    db.commit()
    db.add(
        DeviceCredential(
            device_id=device_b.id, secret_hash=hash_device_secret("secret-three")
        )
    )
    db.commit()

    # Heartbeat message ID is unique per device and can repeat across devices.
    db.add(
        DeviceHeartbeatHistory(
            device_id=device_a.id,
            message_id="msg-unique-0001",
        )
    )
    db.add(
        DeviceHeartbeatHistory(
            device_id=device_b.id,
            message_id="msg-unique-0001",
        )
    )
    db.commit()
    with pytest.raises(IntegrityError):
        db.add(
            DeviceHeartbeatHistory(
                device_id=device_a.id,
                message_id="msg-unique-0001",
            )
        )
        db.commit()
    db.rollback()

    # Restricted deletes protect association history.
    with pytest.raises(IntegrityError):
        db.execute(sa_delete(Robot).where(Robot.id == robot_a.id))
        db.commit()
    db.rollback()
    with pytest.raises(IntegrityError):
        db.execute(sa_delete(Device).where(Device.id == device_a.id))
        db.commit()
    db.rollback()


def test_m02_transaction_rollback_leaves_no_partial_device(db_factory, seed_users):
    from app.services import device_service

    with db_factory() as session:
        admin = session.scalars(select(User).where(User.username == "adminuser")).one()
        with pytest.raises(AppError) as exc:
            device_service.create_device(
                session,
                actor=admin,
                name="Partial Device",
                device_type="rover",
                description=None,
                firmware_version=None,
                configuration={"password": "not-allowed"},
                robot_uid=None,
                current_password=PASSWORD,
            )
        assert exc.value.status_code == 422
        session.rollback()
        assert session.scalars(select(Device)).all() == []


def _seed_concurrent_device(factory, suffix: str) -> str:
    secret = f"{SECRET}-{suffix}"
    with factory() as session:
        device = Device(device_id=f"dev-concurrent-{suffix}", name="Concurrent")
        session.add(device)
        session.flush()
        session.add(
            DeviceCredential(
                device_id=device.id,
                secret_hash=hash_device_secret(secret),
            )
        )
        session.commit()
    return secret


def _heartbeat_worker(factory, device_id: str, secret: str, message_id: str, ip: str):
    from app.services import heartbeat_service

    with factory() as session:
        try:
            result = heartbeat_service.process_heartbeat(
                session,
                device_id=device_id,
                header_device_id=device_id,
                device_secret=secret,
                message_id=message_id,
                source_ip=ip,
            )
            return ("ok", result.device_id)
        except AppError as exc:
            session.rollback()
            return ("error", exc.status_code, exc.error)
        except Exception as exc:  # pragma: no cover - surfaced in assertion
            session.rollback()
            return ("exception", type(exc).__name__, str(exc))


def test_concurrent_heartbeats_distinct_and_replayed_messages(db_factory):
    device_auth_rate_limiter.reset()
    device_heartbeat_rate_limiter.reset()
    distinct_secret = _seed_concurrent_device(db_factory, "distinct")
    with ThreadPoolExecutor(max_workers=4) as pool:
        futures = [
            pool.submit(
                _heartbeat_worker,
                db_factory,
                "dev-concurrent-distinct",
                distinct_secret,
                f"msg-concurrent-{index:04d}",
                f"127.0.0.{index + 1}",
            )
            for index in range(4)
        ]
        results = [future.result() for future in futures]
    assert all(result[0] == "ok" for result in results), results
    with db_factory() as session:
        device = session.scalars(
            select(Device).where(Device.device_id == "dev-concurrent-distinct")
        ).one()
        assert device.last_seen_at is not None
        history = session.scalars(
            select(DeviceHeartbeatHistory).where(
                DeviceHeartbeatHistory.device_id == device.id
            )
        ).all()
        assert len(history) == 4

    replay_secret = _seed_concurrent_device(db_factory, "replay")
    with ThreadPoolExecutor(max_workers=4) as pool:
        futures = [
            pool.submit(
                _heartbeat_worker,
                db_factory,
                "dev-concurrent-replay",
                replay_secret,
                "msg-concurrent-same",
                "127.0.0.50",
            )
            for _ in range(4)
        ]
        replay_results = [future.result() for future in futures]
    successes = [item for item in replay_results if item[0] == "ok"]
    replays = [
        item
        for item in replay_results
        if item[0] == "error" and item[1] == 409 and item[2] == "replay_detected"
    ]
    assert len(successes) == 1, replay_results
    assert len(replays) == 3, replay_results
    with db_factory() as session:
        device = session.scalars(
            select(Device).where(Device.device_id == "dev-concurrent-replay")
        ).one()
        history = session.scalars(
            select(DeviceHeartbeatHistory).where(
                DeviceHeartbeatHistory.device_id == device.id
            )
        ).all()
        assert len(history) == 1


def test_concurrent_association_keeps_one_active_link(db_factory):
    with db_factory() as session:
        robot_a = Robot(robot_uid="rb-concurrent-a", name="A")
        robot_b = Robot(robot_uid="rb-concurrent-b", name="B")
        device = Device(device_id="dev-concurrent-assoc", name="Assoc")
        session.add_all([robot_a, robot_b, device])
        session.commit()
        robot_a_id, robot_b_id, device_id = robot_a.id, robot_b.id, device.id

    def worker(robot_id: int):
        with db_factory() as session:
            try:
                session.add(
                    RobotDeviceAssociation(robot_id=robot_id, device_id=device_id)
                )
                session.commit()
                return "ok"
            except IntegrityError:
                session.rollback()
                return "conflict"

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(worker, [robot_a_id, robot_b_id]))
    assert sorted(results) == ["conflict", "ok"]
    with db_factory() as session:
        active = session.scalars(
            select(RobotDeviceAssociation).where(
                RobotDeviceAssociation.device_id == device_id,
                RobotDeviceAssociation.released_at.is_(None),
            )
        ).all()
        assert len(active) == 1
        if session.get_bind().dialect.name == "sqlite":
            assert session.execute(text("PRAGMA foreign_keys")).scalar() == 1
