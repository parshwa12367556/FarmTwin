"""Data integrity tests for M05 Environmental Monitoring."""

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
from app.core.rate_limit import environment_ingest_rate_limiter
from app.models.device import Device, DeviceCredential
from app.models.environment import EnvironmentReading, EnvironmentThreshold
from app.services import environment_service
from tests.conftest import PASSWORD, auth_headers, login

BACKEND_DIR = Path(__file__).resolve().parents[2]


def _token(client, username):
    response = login(client, username)
    assert response.status_code == 200, response.text
    return auth_headers(response.json()["access_token"])


def _run_alembic(database_url: str, *args: str) -> subprocess.CompletedProcess:
    env = os.environ.copy()
    env["FT_SECRET_KEY"] = "m05-migration-test-secret-key-0123456789abcdef"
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


def test_m05_migration_upgrade_downgrade_and_reupgrade(tmp_path):
    db_file = tmp_path / "m05_migration.db"
    url = f"sqlite:///{db_file.as_posix()}"
    upgrade = _run_alembic(url, "upgrade", "head")
    assert upgrade.returncode == 0, upgrade.stderr
    tables = _tables(db_file)
    assert {
        "environment_readings",
        "environment_thresholds",
    } <= tables
    # M01-M04 tables and seeds stay intact.
    assert {
        "users",
        "roles",
        "permissions",
        "robots",
        "devices",
        "soil_readings",
        "soil_calibrations",
        "soil_thresholds",
        "soil_crop_profiles",
    } <= tables
    connection = sqlite3.connect(db_file)
    try:
        version = connection.execute(
            "select version_num from alembic_version"
        ).fetchone()[0]
        assert version == "a8b4c2d9e1f3"
        assert connection.execute("select count(*) from permissions").fetchone()[0] == 19
        assert (
            connection.execute("select count(*) from role_permissions").fetchone()[0]
            == 30
        )
        assert (
            connection.execute("select count(*) from soil_crop_profiles").fetchone()[0]
            == 7
        )
        # No fake environmental readings are seeded.
        assert (
            connection.execute("select count(*) from environment_readings").fetchone()[0]
            == 0
        )
        assert (
            connection.execute("select count(*) from environment_thresholds").fetchone()[0]
            == 0
        )
        indexes = {
            row[0]
            for row in connection.execute(
                "select name from sqlite_master where type='index' and sql is not null"
            ).fetchall()
        }
        for name in (
            "ix_environment_readings_device_recorded",
            "ix_environment_readings_device_received",
            "ix_environment_readings_received",
        ):
            assert name in indexes
    finally:
        connection.close()

    downgrade = _run_alembic(url, "downgrade", "c4d9a7e1f2b3")
    assert downgrade.returncode == 0, downgrade.stderr
    downgraded = _tables(db_file)
    assert not {
        "environment_readings",
        "environment_thresholds",
    } & downgraded
    assert {"devices", "soil_readings"} <= downgraded
    again = _run_alembic(url, "upgrade", "head")
    assert again.returncode == 0, again.stderr


def test_m05_database_constraints_and_referential_integrity(db):
    device_a = Device(device_id="dev-env-constraint-a", name="Env A")
    device_b = Device(device_id="dev-env-constraint-b", name="Env B")
    db.add_all([device_a, device_b])
    db.commit()
    now = datetime.now(timezone.utc)
    reading = EnvironmentReading(
        device_id=device_a.id,
        message_id="msg-env-constraint-0001",
        schema_version="1",
        recorded_at=now,
        received_at=now,
        source="measured",
        temperature_c=28.0,
        humidity_percent=60.0,
        rain_status="dry",
    )
    db.add(reading)
    db.commit()

    # Unique message id per device; same id allowed for another device.
    with pytest.raises(IntegrityError):
        db.add(
            EnvironmentReading(
                device_id=device_a.id,
                message_id="msg-env-constraint-0001",
                schema_version="1",
                recorded_at=now,
                received_at=now,
                source="measured",
                temperature_c=29.0,
            )
        )
        db.commit()
    db.rollback()
    db.add(
        EnvironmentReading(
            device_id=device_b.id,
            message_id="msg-env-constraint-0001",
            schema_version="1",
            recorded_at=now,
            received_at=now,
            source="measured",
            temperature_c=29.0,
        )
    )
    db.commit()

    for kwargs in (
        {"source": "unknown", "temperature_c": 25.0},
        {"source": "measured"},
        {"source": "measured", "temperature_c": 80.5},
        {"source": "measured", "temperature_c": -41.0},
        {"source": "measured", "humidity_percent": 100.1},
        {"source": "measured", "humidity_percent": -0.5},
        {"source": "measured", "rain_status": "storm"},
        {"source": "measured", "temperature_c": 50.0, "humidity_percent": 50.0, "rain_status": "bad"},
    ):
        with pytest.raises(IntegrityError):
            db.add(
                EnvironmentReading(
                    device_id=device_a.id,
                    message_id=f"msg-env-bad-{len(kwargs)}",
                    schema_version="1",
                    recorded_at=now,
                    received_at=now,
                    **kwargs,
                )
            )
            db.commit()
        db.rollback()

    with pytest.raises(IntegrityError):
        db.add(
            EnvironmentReading(
                device_id=999999,
                message_id="msg-env-fk-0001",
                schema_version="1",
                recorded_at=now,
                received_at=now,
                source="measured",
                temperature_c=25.0,
            )
        )
        db.commit()
    db.rollback()

    # One threshold row per device; min must not exceed max.
    db.add(
        EnvironmentThreshold(
            device_id=device_a.id,
            temperature_min_c=10,
            temperature_max_c=35,
            humidity_min_percent=40,
            humidity_max_percent=80,
        )
    )
    db.commit()
    with pytest.raises(IntegrityError):
        db.add(EnvironmentThreshold(device_id=device_a.id, temperature_min_c=20))
        db.commit()
    db.rollback()
    with pytest.raises(IntegrityError):
        db.add(
            EnvironmentThreshold(
                device_id=device_b.id, temperature_min_c=50, temperature_max_c=40
            )
        )
        db.commit()
    db.rollback()
    with pytest.raises(IntegrityError):
        db.add(
            EnvironmentThreshold(
                device_id=device_b.id,
                humidity_min_percent=90,
                humidity_max_percent=80,
            )
        )
        db.commit()
    db.rollback()
    # Deleting a device cascades to its environment rows.
    db.delete(device_a)
    db.commit()
    assert db.scalars(
        select(EnvironmentReading).where(
            EnvironmentReading.device_id == device_a.id
        )
    ).all() == []
    assert db.scalars(
        select(EnvironmentThreshold).where(
            EnvironmentThreshold.device_id == device_a.id
        )
    ).all() == []


def test_m05_failed_ingest_rolls_back_without_partial_state(db_factory):
    environment_ingest_rate_limiter.reset()
    with db_factory() as session:
        device = Device(device_id="dev-env-rollback", name="Env Rollback")
        session.add(device)
        session.flush()
        secret = "env-rollback-secret-0123456789"
        session.add(
            DeviceCredential(
                device_id=device.id, secret_hash=hash_device_secret(secret)
            )
        )
        session.commit()
        public_id = device.device_id

    now = datetime.now(timezone.utc)
    with db_factory() as session:
        with pytest.raises(AppError) as exc:
            environment_service.process_environment_telemetry(
                session,
                device_id=public_id,
                header_device_id=public_id,
                device_secret=secret,
                schema_version="1",
                message_id="msg-env-rollback-0001",
                device_timestamp=now,
                source="measured",
                temperature_c=95.0,
                humidity_percent=None,
                rain_status=None,
            )
        assert exc.value.status_code == 422
        session.rollback()
    with db_factory() as session:
        assert session.scalars(select(EnvironmentReading)).all() == []
        stored = session.scalars(
            select(Device).where(Device.device_id == public_id)
        ).one()
        assert stored.last_seen_at is None

    # Accepted ingest followed by a replay keeps only the first row/state.
    with db_factory() as session:
        environment_service.process_environment_telemetry(
            session,
            device_id=public_id,
            header_device_id=public_id,
            device_secret=secret,
            schema_version="1",
            message_id="msg-env-rollback-0002",
            device_timestamp=now,
            source="measured",
            temperature_c=25.0,
            humidity_percent=60.0,
            rain_status="dry",
        )
    with db_factory() as session:
        first_seen = session.scalars(
            select(Device).where(Device.device_id == public_id)
        ).one().last_seen_at
        with pytest.raises(AppError) as exc:
            environment_service.process_environment_telemetry(
                session,
                device_id=public_id,
                header_device_id=public_id,
                device_secret=secret,
                schema_version="1",
                message_id="msg-env-rollback-0002",
                device_timestamp=now + timedelta(seconds=1),
                source="measured",
                temperature_c=26.0,
                humidity_percent=60.0,
                rain_status="dry",
            )
        assert exc.value.status_code == 409
        assert exc.value.error == "replay_detected"
    with db_factory() as session:
        rows = session.scalars(select(EnvironmentReading)).all()
        assert len(rows) == 1
        assert rows[0].temperature_c == 25.0
        stored = session.scalars(
            select(Device).where(Device.device_id == public_id)
        ).one()
        assert stored.last_seen_at == first_seen


def _seed_device(factory, suffix: str) -> str:
    secret = f"concurrent-env-secret-{suffix}-0123456789"
    with factory() as session:
        device = Device(
            device_id=f"dev-env-concurrent-{suffix}", name="Concurrent Env"
        )
        session.add(device)
        session.flush()
        session.add(
            DeviceCredential(
                device_id=device.id, secret_hash=hash_device_secret(secret)
            )
        )
        session.commit()
    return secret


def _worker(factory, device_id: str, secret: str, message_id: str, ip: str):
    with factory() as session:
        try:
            result = environment_service.process_environment_telemetry(
                session,
                device_id=device_id,
                header_device_id=device_id,
                device_secret=secret,
                schema_version="1",
                message_id=message_id,
                device_timestamp=datetime.now(timezone.utc),
                source="measured",
                temperature_c=26.0,
                humidity_percent=64.0,
                rain_status="dry",
                source_ip=ip,
            )
            return ("ok", result.message_id)
        except AppError as exc:
            session.rollback()
            return ("error", exc.status_code, exc.error)
        except Exception as exc:  # pragma: no cover
            session.rollback()
            return ("exception", type(exc).__name__, str(exc))


def test_m05_concurrent_ingest_distinct_and_replayed_messages(db_factory):
    environment_ingest_rate_limiter.reset()
    secret = _seed_device(db_factory, "distinct")
    with ThreadPoolExecutor(max_workers=4) as pool:
        futures = [
            pool.submit(
                _worker,
                db_factory,
                "dev-env-concurrent-distinct",
                secret,
                f"msg-env-concurrent-{index:04d}",
                f"127.0.0.{index + 1}",
            )
            for index in range(4)
        ]
        results = [future.result() for future in futures]
    assert all(item[0] == "ok" for item in results), results
    with db_factory() as session:
        device = session.scalars(
            select(Device).where(Device.device_id == "dev-env-concurrent-distinct")
        ).one()
        assert len(
            session.scalars(
                select(EnvironmentReading).where(
                    EnvironmentReading.device_id == device.id
                )
            ).all()
        ) == 4

    replay_secret = _seed_device(db_factory, "replay")
    with ThreadPoolExecutor(max_workers=4) as pool:
        futures = [
            pool.submit(
                _worker,
                db_factory,
                "dev-env-concurrent-replay",
                replay_secret,
                "msg-env-concurrent-same",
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
            select(Device).where(Device.device_id == "dev-env-concurrent-replay")
        ).one()
        assert len(
            session.scalars(
                select(EnvironmentReading).where(
                    EnvironmentReading.device_id == device.id
                )
            ).all()
        ) == 1


def test_m05_large_history_paginates_consistently(client, seed_users, db_factory):
    admin = _token(client, "adminuser")
    viewer = _token(client, "vieweruser")
    robot = client.post(
        "/api/v1/robots",
        headers=admin,
        json={"name": "Large Env Rover", "current_password": PASSWORD},
    ).json()
    device = client.post(
        "/api/v1/devices",
        headers=admin,
        json={
            "name": "Large Env Node",
            "robot_uid": robot["robot_uid"],
            "current_password": PASSWORD,
        },
    ).json()
    assigned = client.post(
        f"/api/v1/robots/{robot['robot_uid']}/users",
        headers=admin,
        json={"user_id": seed_users["viewer"]["id"], "current_password": PASSWORD},
    )
    assert assigned.status_code == 201
    base = datetime.now(timezone.utc) - timedelta(hours=1)
    with db_factory() as session:
        public = session.scalars(
            select(Device).where(Device.device_id == device["device_id"])
        ).one()
        for index in range(250):
            session.add(
                EnvironmentReading(
                    device_id=public.id,
                    message_id=f"msg-env-large-{index:05d}",
                    schema_version="1",
                    recorded_at=base + timedelta(seconds=index),
                    received_at=base + timedelta(seconds=index),
                    source="measured",
                    temperature_c=20.0 + (index % 15),
                    humidity_percent=50.0 + (index % 40),
                    rain_status="dry" if index % 2 else "rain",
                )
            )
        session.commit()
    page_one = client.get(
        f"/api/v1/devices/{device['device_id']}/environment/readings?limit=100&offset=0",
        headers=admin,
    ).json()
    page_two = client.get(
        f"/api/v1/devices/{device['device_id']}/environment/readings?limit=100&offset=100",
        headers=admin,
    ).json()
    page_three = client.get(
        f"/api/v1/devices/{device['device_id']}/environment/readings?limit=100&offset=200",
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
    assert ids_one[0] == "msg-env-large-00249"
    assert ids_three[-1] == "msg-env-large-00000"
    viewer_page = client.get(
        f"/api/v1/devices/{device['device_id']}/environment/readings?limit=100",
        headers=viewer,
    )
    assert viewer_page.status_code == 200
    assert viewer_page.json()["total"] == 250
