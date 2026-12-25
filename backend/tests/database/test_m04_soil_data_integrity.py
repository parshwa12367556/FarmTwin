"""Data integrity tests for M04 Soil Monitoring."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
import os
from pathlib import Path
import sqlite3
import subprocess
import sys

import pytest
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.core.device_security import hash_device_secret
from app.core.exceptions import AppError
from app.core.rate_limit import soil_ingest_rate_limiter
from app.models.device import Device, DeviceCredential
from app.models.soil import (
    CropSoilProfile,
    SoilCalibration,
    SoilReading,
    SoilThreshold,
)
from app.models.user import User
from app.services import soil_service
from tests.conftest import PASSWORD, auth_headers, login

BACKEND_DIR = Path(__file__).resolve().parents[2]


def _token(client, username):
    response = login(client, username)
    assert response.status_code == 200, response.text
    return auth_headers(response.json()["access_token"])


def _run_alembic(database_url: str, *args: str) -> subprocess.CompletedProcess:
    env = os.environ.copy()
    env["FT_SECRET_KEY"] = "m04-migration-test-secret-key-0123456789abcdef"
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


def test_m04_migration_upgrade_downgrade_and_reupgrade(tmp_path):
    db_file = tmp_path / "m04_migration.db"
    url = f"sqlite:///{db_file.as_posix()}"
    upgrade = _run_alembic(url, "upgrade", "head")
    assert upgrade.returncode == 0, upgrade.stderr
    tables = _tables(db_file)
    assert {
        "soil_readings",
        "soil_calibrations",
        "soil_thresholds",
        "soil_crop_profiles",
    } <= tables
    # M01/M02 baseline tables and permission seeds are unchanged.
    assert {
        "users",
        "roles",
        "permissions",
        "auth_audit_events",
        "robots",
        "devices",
        "robot_user_assignments",
        "robot_device_associations",
        "device_credentials",
        "device_heartbeat_history",
    } <= tables
    connection = sqlite3.connect(db_file)
    try:
        version = connection.execute(
            "select version_num from alembic_version"
        ).fetchone()[0]
        assert version == "c4d9a7e1f2b3"
        assert connection.execute("select count(*) from permissions").fetchone()[0] == 19
        assert (
            connection.execute("select count(*) from role_permissions").fetchone()[0]
            == 30
        )
        crops = connection.execute(
            "select crop_code, crop_name from soil_crop_profiles order by id"
        ).fetchall()
        assert crops == [
            ("CR-SC", "Sugarcane"),
            ("CR-PD", "Paddy (Rice)"),
            ("CR-GN", "Groundnut"),
            ("CR-TU", "Turmeric"),
            ("CR-CH", "Chilli"),
            ("CR-JW", "Jowar"),
            ("CR-TB", "Tobacco"),
        ]
        # No threshold value is invented by the migration.
        assert (
            connection.execute(
                "select count(*) from soil_crop_profiles "
                "where moisture_min_percent is not null "
                "or moisture_max_percent is not null "
                "or ph_min is not null or ph_max is not null"
            ).fetchone()[0]
            == 0
        )
        indexes = {
            row[0]: row[1]
            for row in connection.execute(
                "select name, sql from sqlite_master where type='index' and sql is not null"
            ).fetchall()
        }
        for name in (
            "ix_soil_readings_device_recorded",
            "ix_soil_readings_device_received",
            "ix_soil_readings_received",
            "ix_soil_calibrations_device_calibrated",
        ):
            assert name in indexes
    finally:
        connection.close()

    downgrade = _run_alembic(url, "downgrade", "b8e4f1c2a9d7")
    assert downgrade.returncode == 0, downgrade.stderr
    downgraded = _tables(db_file)
    assert not {
        "soil_readings",
        "soil_calibrations",
        "soil_thresholds",
        "soil_crop_profiles",
    } & downgraded
    assert {"devices", "robots", "users", "auth_audit_events"} <= downgraded
    again = _run_alembic(url, "upgrade", "head")
    assert again.returncode == 0, again.stderr


def test_m04_database_constraints_and_referential_integrity(db):
    device_a = Device(device_id="dev-soil-constraint-a", name="Soil A")
    device_b = Device(device_id="dev-soil-constraint-b", name="Soil B")
    db.add_all([device_a, device_b])
    db.commit()

    now = datetime.now(timezone.utc)
    reading = SoilReading(
        device_id=device_a.id,
        message_id="msg-constraint-0001",
        schema_version="1",
        recorded_at=now,
        received_at=now,
        source="measured",
        soil_moisture_raw=40.0,
        soil_ph_raw=6.5,
    )
    db.add(reading)
    db.commit()

    # Unique message ID per device; the same msg_id is allowed on another device.
    with pytest.raises(IntegrityError):
        db.add(
            SoilReading(
                device_id=device_a.id,
                message_id="msg-constraint-0001",
                schema_version="1",
                recorded_at=now,
                received_at=now,
                source="measured",
                soil_moisture_raw=41.0,
            )
        )
        db.commit()
    db.rollback()
    db.add(
        SoilReading(
            device_id=device_b.id,
            message_id="msg-constraint-0001",
            schema_version="1",
            recorded_at=now,
            received_at=now,
            source="measured",
            soil_moisture_raw=41.0,
        )
    )
    db.commit()

    # Check constraints reject bad source, missing values and out-of-range values.
    for kwargs in (
        {"source": "unknown", "soil_moisture_raw": 40.0},
        {"source": "measured"},
        {"source": "measured", "soil_moisture_raw": 101.0},
        {"source": "measured", "soil_ph_raw": -0.1},
        {"source": "measured", "soil_moisture_raw": 50.0, "soil_ph_raw": 14.1},
    ):
        with pytest.raises(IntegrityError):
            db.add(
                SoilReading(
                    device_id=device_a.id,
                    message_id=f"msg-bad-{len(kwargs)}",
                    schema_version="1",
                    recorded_at=now,
                    received_at=now,
                    **kwargs,
                )
            )
            db.commit()
        db.rollback()

    # Foreign key: readings need an existing device.
    with pytest.raises(IntegrityError):
        db.add(
            SoilReading(
                device_id=999999,
                message_id="msg-fk-0001",
                schema_version="1",
                recorded_at=now,
                received_at=now,
                source="measured",
                soil_moisture_raw=40.0,
            )
        )
        db.commit()
    db.rollback()

    # Deleting a calibration keeps the reading and clears only its reference.
    calibration = SoilCalibration(
        device_id=device_a.id,
        calibrated_at=now,
    )
    db.add(calibration)
    db.commit()
    stored = db.scalars(
        select(SoilReading).where(SoilReading.message_id == "msg-constraint-0001")
    ).first()
    stored.calibration_id = calibration.id
    db.commit()
    db.delete(calibration)
    db.commit()
    db.refresh(stored)
    assert stored.calibration_id is None

    # One threshold row per device; min must not exceed max.
    db.add(SoilThreshold(device_id=device_a.id, moisture_min_percent=20, moisture_max_percent=60))
    db.commit()
    with pytest.raises(IntegrityError):
        db.add(SoilThreshold(device_id=device_a.id, moisture_min_percent=10))
        db.commit()
    db.rollback()
    with pytest.raises(IntegrityError):
        db.add(
            SoilThreshold(
                device_id=device_b.id,
                moisture_min_percent=70,
                moisture_max_percent=60,
            )
        )
        db.commit()
    db.rollback()
    with pytest.raises(IntegrityError):
        db.add(CropSoilProfile(crop_code="CR-SC", crop_name="Duplicate"))
        db.commit()
    db.rollback()


def test_m04_failed_ingest_rolls_back_without_partial_state(
    db_factory, seed_users
):
    soil_ingest_rate_limiter.reset()
    with db_factory() as session:
        admin = session.scalars(select(User).where(User.username == "adminuser")).one()
        admin_id = admin.id
        device = Device(device_id="dev-rollback-soil", name="Rollback Soil")
        session.add(device)
        session.flush()
        secret = "rollback-soil-secret-0123456789"
        session.add(
            DeviceCredential(
                device_id=device.id,
                secret_hash=hash_device_secret(secret),
            )
        )
        session.commit()
        device_public_id = device.device_id

    now = datetime.now(timezone.utc)
    with db_factory() as session:
        admin = session.get(User, admin_id)
        with pytest.raises(AppError) as exc:
            soil_service.process_soil_telemetry(
                session,
                device_id=device_public_id,
                header_device_id=device_public_id,
                device_secret=secret,
                schema_version="1",
                message_id="msg-rollback-0001",
                device_timestamp=now,
                source="measured",
                soil_moisture_percent=101.0,
                soil_ph=None,
            )
        # Service-level range validation rejects before any database write.
        assert exc.value.status_code == 422
        session.rollback()
    with db_factory() as session:
        assert session.scalars(select(SoilReading)).all() == []
        stored_device = session.scalars(
            select(Device).where(Device.device_id == device_public_id)
        ).one()
        assert stored_device.last_seen_at is None

    # Accepted ingest followed by a replay: the replay rolls back and keeps
    # only the first reading and the first last-seen time.
    with db_factory() as session:
        soil_service.process_soil_telemetry(
            session,
            device_id=device_public_id,
            header_device_id=device_public_id,
            device_secret=secret,
            schema_version="1",
            message_id="msg-rollback-0002",
            device_timestamp=now,
            source="measured",
            soil_moisture_percent=40.0,
            soil_ph=6.5,
        )
    with db_factory() as session:
        first_device = session.scalars(
            select(Device).where(Device.device_id == device_public_id)
        ).one()
        first_seen = first_device.last_seen_at
        with pytest.raises(AppError) as exc:
            soil_service.process_soil_telemetry(
                session,
                device_id=device_public_id,
                header_device_id=device_public_id,
                device_secret=secret,
                schema_version="1",
                message_id="msg-rollback-0002",
                device_timestamp=now + timedelta(seconds=1),
                source="measured",
                soil_moisture_percent=50.0,
                soil_ph=6.5,
            )
        assert exc.value.status_code == 409
        assert exc.value.error == "replay_detected"
    with db_factory() as session:
        rows = session.scalars(select(SoilReading)).all()
        assert len(rows) == 1
        assert rows[0].soil_moisture_raw == 40.0
        stored_device = session.scalars(
            select(Device).where(Device.device_id == device_public_id)
        ).one()
        assert stored_device.last_seen_at == first_seen


def _seed_soil_device(factory, suffix: str) -> str:
    secret = f"concurrent-soil-secret-{suffix}-0123456789"
    with factory() as session:
        device = Device(device_id=f"dev-soil-concurrent-{suffix}", name="Concurrent Soil")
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


def _soil_worker(factory, device_id: str, secret: str, message_id: str, ip: str):
    with factory() as session:
        try:
            result = soil_service.process_soil_telemetry(
                session,
                device_id=device_id,
                header_device_id=device_id,
                device_secret=secret,
                schema_version="1",
                message_id=message_id,
                device_timestamp=datetime.now(timezone.utc),
                source="measured",
                soil_moisture_percent=42.0,
                soil_ph=6.8,
                source_ip=ip,
            )
            return ("ok", result.message_id)
        except AppError as exc:
            session.rollback()
            return ("error", exc.status_code, exc.error)
        except Exception as exc:  # pragma: no cover - surfaced in assertion
            session.rollback()
            return ("exception", type(exc).__name__, str(exc))


def test_m04_concurrent_ingest_distinct_and_replayed_messages(db_factory):
    soil_ingest_rate_limiter.reset()
    distinct_secret = _seed_soil_device(db_factory, "distinct")
    with ThreadPoolExecutor(max_workers=4) as pool:
        futures = [
            pool.submit(
                _soil_worker,
                db_factory,
                "dev-soil-concurrent-distinct",
                distinct_secret,
                f"msg-soil-concurrent-{index:04d}",
                f"127.0.0.{index + 1}",
            )
            for index in range(4)
        ]
        results = [future.result() for future in futures]
    assert all(result[0] == "ok" for result in results), results
    with db_factory() as session:
        device = session.scalars(
            select(Device).where(Device.device_id == "dev-soil-concurrent-distinct")
        ).one()
        readings = session.scalars(
            select(SoilReading).where(SoilReading.device_id == device.id)
        ).all()
        assert len(readings) == 4

    replay_secret = _seed_soil_device(db_factory, "replay")
    with ThreadPoolExecutor(max_workers=4) as pool:
        futures = [
            pool.submit(
                _soil_worker,
                db_factory,
                "dev-soil-concurrent-replay",
                replay_secret,
                "msg-soil-concurrent-same",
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
            select(Device).where(Device.device_id == "dev-soil-concurrent-replay")
        ).one()
        readings = session.scalars(
            select(SoilReading).where(SoilReading.device_id == device.id)
        ).all()
        assert len(readings) == 1


def test_m04_large_history_paginates_consistently(client, seed_users, db_factory):
    admin = _token(client, "adminuser")
    viewer = _token(client, "vieweruser")
    robot = client.post(
        "/api/v1/robots",
        headers=admin,
        json={"name": "Large History Soil Rover", "current_password": PASSWORD},
    ).json()
    device = client.post(
        "/api/v1/devices",
        headers=admin,
        json={
            "name": "Large History Soil Node",
            "robot_uid": robot["robot_uid"],
            "current_password": PASSWORD,
        },
    ).json()
    assigned = client.post(
        f"/api/v1/robots/{robot['robot_uid']}/users",
        headers=admin,
        json={"user_id": seed_users["viewer"]["id"], "current_password": PASSWORD},
    )
    assert assigned.status_code == 201, assigned.text

    base = datetime.now(timezone.utc) - timedelta(hours=1)
    with db_factory() as session:
        public = session.scalars(
            select(Device).where(Device.device_id == device["device_id"])
        ).one()
        for index in range(250):
            session.add(
                SoilReading(
                    device_id=public.id,
                    message_id=f"msg-large-{index:05d}",
                    schema_version="1",
                    recorded_at=base + timedelta(seconds=index),
                    received_at=base + timedelta(seconds=index),
                    source="measured",
                    soil_moisture_raw=float(index % 100),
                    soil_ph_raw=6.5,
                )
            )
        session.commit()

    page_one = client.get(
        f"/api/v1/devices/{device['device_id']}/soil/readings?limit=100&offset=0",
        headers=admin,
    ).json()
    page_two = client.get(
        f"/api/v1/devices/{device['device_id']}/soil/readings?limit=100&offset=100",
        headers=admin,
    ).json()
    page_three = client.get(
        f"/api/v1/devices/{device['device_id']}/soil/readings?limit=100&offset=200",
        headers=admin,
    ).json()
    assert page_one["total"] == page_two["total"] == page_three["total"] == 250
    ids_one = [item["message_id"] for item in page_one["items"]]
    ids_two = [item["message_id"] for item in page_two["items"]]
    ids_three = [item["message_id"] for item in page_three["items"]]
    assert len(ids_one) == 100 and len(ids_two) == 100 and len(ids_three) == 50
    assert set(ids_one).isdisjoint(ids_two)
    assert set(ids_one).isdisjoint(ids_three)
    assert set(ids_two).isdisjoint(ids_three)
    assert ids_one[0] == "msg-large-00249"
    assert ids_three[-1] == "msg-large-00000"

    viewer_page = client.get(
        f"/api/v1/devices/{device['device_id']}/soil/readings?limit=100",
        headers=viewer,
    )
    assert viewer_page.status_code == 200
    assert viewer_page.json()["total"] == 250
