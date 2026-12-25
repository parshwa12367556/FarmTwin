"""Data integrity tests for M03 Main Dashboard."""

from __future__ import annotations

from datetime import timedelta
import os
from pathlib import Path
import sqlite3
import subprocess
import sys

from sqlalchemy import select

from app.database.base import utcnow
from app.models.device import Device
from app.models.user import User
from app.services import audit_service
from tests.conftest import PASSWORD, auth_headers, login

BACKEND_DIR = Path(__file__).resolve().parents[2]


def _token(client, username):
    response = login(client, username)
    assert response.status_code == 200, response.text
    return auth_headers(response.json()["access_token"])


def _robot(client, admin, name):
    response = client.post(
        "/api/v1/robots",
        headers=admin,
        json={"name": name, "current_password": PASSWORD},
    )
    assert response.status_code == 201, response.text
    return response.json()


def _device(client, admin, name, robot_uid=None, **overrides):
    payload = {"name": name, "current_password": PASSWORD}
    if robot_uid:
        payload["robot_uid"] = robot_uid
    payload.update(overrides)
    response = client.post("/api/v1/devices", headers=admin, json=payload)
    assert response.status_code == 201, response.text
    return response.json()


def _heartbeat(client, device_id, secret, message_id):
    response = client.post(
        f"/api/v1/devices/{device_id}/heartbeat",
        headers={"X-Device-Id": device_id, "X-Device-Secret": secret},
        json={"message_id": message_id},
    )
    assert response.status_code == 200, response.text


def _run_alembic(database_url: str, *args: str) -> subprocess.CompletedProcess:
    env = os.environ.copy()
    env["FT_SECRET_KEY"] = "m03-migration-test-secret-key-0123456789abcdef"
    env["FT_DATABASE_URL"] = database_url
    return subprocess.run(
        [sys.executable, "-m", "alembic", *args],
        cwd=BACKEND_DIR,
        env=env,
        capture_output=True,
        text=True,
        timeout=60,
    )


def test_m03_keeps_dashboard_stateless_and_schema_evolves_through_m04(tmp_path):
    db_file = tmp_path / "m03_schema.db"
    url = f"sqlite:///{db_file.as_posix()}"
    upgrade = _run_alembic(url, "upgrade", "head")
    assert upgrade.returncode == 0, upgrade.stderr
    connection = sqlite3.connect(db_file)
    try:
        tables = {
            row[0]
            for row in connection.execute(
                "select name from sqlite_master where type='table'"
            ).fetchall()
        }
        assert "dashboard" not in " ".join(tables)
        assert {
            "users",
            "roles",
            "permissions",
            "auth_audit_events",
            "robots",
            "robot_user_assignments",
            "devices",
            "device_credentials",
            "robot_device_associations",
            "device_heartbeat_history",
        } <= tables
        # M03 added no tables. The current head includes M04 soil tables
        # and M05 environment tables; M01/M02 tables and seeds stay unchanged.
        assert {
            "soil_readings",
            "soil_calibrations",
            "soil_thresholds",
            "soil_crop_profiles",
            "environment_readings",
            "environment_thresholds",
        } <= tables
        version = connection.execute(
            "select version_num from alembic_version"
        ).fetchone()[0]
        assert version == "d5e1b8f3a2c4"
        assert connection.execute("select count(*) from permissions").fetchone()[0] == 19
        assert (
            connection.execute("select count(*) from role_permissions").fetchone()[0]
            == 30
        )
    finally:
        connection.close()


def test_missing_data_and_offline_states_are_reported_honestly(
    client, seed_users, db_factory
):
    admin = _token(client, "adminuser")
    empty_robot = _robot(client, admin, "No Sensor Rover")
    robotics = client.get("/api/v1/dashboard/robot-overview", headers=admin).json()
    item = next(
        row for row in robotics["items"] if row["robot_uid"] == empty_robot["robot_uid"]
    )
    assert item["online"] is False
    assert item["connectivity_status"] == "offline"
    assert item["associated_devices"] == []
    assert item["last_communication_at"] is None

    device = _device(client, admin, "No Heartbeat Node")
    devices = client.get("/api/v1/dashboard/device-overview", headers=admin).json()
    item = next(
        row for row in devices["items"] if row["device_id"] == device["device_id"]
    )
    assert item["last_heartbeat_at"] is None
    assert item["online"] is False
    assert item["communication_health"] == "no_heartbeat"
    assert item["firmware_version"] is None

    # A stored old heartbeat is stale, not online.
    with db_factory() as session:
        stored = session.scalars(
            select(Device).where(Device.device_id == device["device_id"])
        ).one()
        stored.last_seen_at = utcnow() - timedelta(seconds=3600)
        session.commit()
    devices = client.get("/api/v1/dashboard/device-overview", headers=admin).json()
    item = next(
        row for row in devices["items"] if row["device_id"] == device["device_id"]
    )
    assert item["online"] is False
    assert item["communication_health"] == "stale"
    assert item["last_heartbeat_at"] is not None

    # A missing last_seen_at on an active device stays no_heartbeat.
    with db_factory() as session:
        stored = session.scalars(
            select(Device).where(Device.device_id == device["device_id"])
        ).one()
        stored.last_seen_at = None
        session.commit()
    devices = client.get("/api/v1/dashboard/device-overview", headers=admin).json()
    item = next(
        row for row in devices["items"] if row["device_id"] == device["device_id"]
    )
    assert item["communication_health"] == "no_heartbeat"

    summary = client.get("/api/v1/dashboard/summary", headers=admin).json()
    assert summary["counts"]["devices_online"] == 0
    assert summary["counts"]["robots_online"] == 0
    assert summary["counts"]["devices_total"] == 1
    assert summary["counts"]["robots_total"] == 1

    # An inactive device is described as disabled and its robot has no link.
    disabled = client.patch(
        f"/api/v1/devices/{device['device_id']}/status",
        headers=admin,
        json={"status": "inactive", "current_password": PASSWORD},
    )
    assert disabled.status_code == 200, disabled.text
    devices = client.get("/api/v1/dashboard/device-overview", headers=admin).json()
    item = next(
        row for row in devices["items"] if row["device_id"] == device["device_id"]
    )
    assert item["online"] is False
    assert item["communication_health"] == "disabled"
    assert item["associated_robot"] is None


def test_duplicate_devices_per_robot_do_not_double_count(
    client, seed_users
):
    admin = _token(client, "adminuser")
    viewer = _token(client, "vieweruser")
    robot_a = _robot(client, admin, "Dual Node Rover")
    robot_b = _robot(client, admin, "Inactive Rover")
    device_a1 = _device(client, admin, "Dual Node 1", robot_a["robot_uid"])
    device_a2 = _device(client, admin, "Dual Node 2", robot_a["robot_uid"])
    device_b = _device(client, admin, "Inactive Rover Node", robot_b["robot_uid"])
    _heartbeat(client, device_a1["device_id"], device_a1["device_secret"], "msg-dup-0001")
    _heartbeat(client, device_a2["device_id"], device_a2["device_secret"], "msg-dup-0002")
    _heartbeat(client, device_b["device_id"], device_b["device_secret"], "msg-dup-0003")
    inactive = client.patch(
        f"/api/v1/robots/{robot_b['robot_uid']}/status",
        headers=admin,
        json={"status": "inactive", "current_password": PASSWORD},
    )
    assert inactive.status_code == 200, inactive.text
    assigned = client.post(
        f"/api/v1/robots/{robot_a['robot_uid']}/users",
        headers=admin,
        json={"user_id": seed_users["viewer"]["id"], "current_password": PASSWORD},
    )
    assert assigned.status_code == 201, assigned.text

    admin_counts = client.get("/api/v1/dashboard/summary", headers=admin).json()["counts"]
    assert admin_counts["robots_total"] == 2
    assert admin_counts["robots_active"] == 1
    assert admin_counts["robots_inactive"] == 1
    assert admin_counts["robots_online"] == 1
    assert admin_counts["robots_offline"] == 1
    assert admin_counts["devices_total"] == 3
    assert admin_counts["devices_online"] == 3
    assert admin_counts["devices_offline"] == 0

    viewer_summary = client.get("/api/v1/dashboard/summary", headers=viewer).json()
    viewer_counts = viewer_summary["counts"]
    assert viewer_counts["robots_total"] == 1
    assert viewer_counts["robots_online"] == 1
    assert viewer_counts["devices_total"] == 2
    assert viewer_counts["devices_online"] == 2
    robot_items = client.get(
        "/api/v1/dashboard/robot-overview", headers=viewer
    ).json()["items"]
    assert len(robot_items) == 1
    assert len(robot_items[0]["associated_devices"]) == 2


def test_large_activity_history_paginates_consistently_and_stays_scoped(
    client, seed_users, db_factory
):
    admin = _token(client, "adminuser")
    viewer = _token(client, "vieweruser")
    robot_a = _robot(client, admin, "History Rover A")
    robot_b = _robot(client, admin, "History Rover B")
    assigned = client.post(
        f"/api/v1/robots/{robot_a['robot_uid']}/users",
        headers=admin,
        json={"user_id": seed_users["viewer"]["id"], "current_password": PASSWORD},
    )
    assert assigned.status_code == 201, assigned.text

    with db_factory() as session:
        admin_id = session.scalars(
            select(User.id).where(User.username == "adminuser")
        ).one()
        for index in range(120):
            audit_service.record_event(
                session,
                "robot_registered",
                actor_user_id=admin_id,
                metadata={"robot_uid": robot_a["robot_uid"], "sequence": index},
            )
        for index in range(80):
            audit_service.record_event(
                session,
                "robot_registered",
                actor_user_id=admin_id,
                metadata={"robot_uid": robot_b["robot_uid"], "sequence": index},
            )
        session.commit()

    admin_total = client.get(
        "/api/v1/dashboard/recent-activities?limit=1", headers=admin
    ).json()["total"]
    assert admin_total >= 200
    viewer_total = client.get(
        "/api/v1/dashboard/recent-activities?limit=1", headers=viewer
    ).json()["total"]
    assert viewer_total >= 120
    assert viewer_total < admin_total

    page_one = client.get(
        "/api/v1/dashboard/recent-activities?limit=100&offset=0", headers=admin
    ).json()
    page_two = client.get(
        "/api/v1/dashboard/recent-activities?limit=100&offset=100", headers=admin
    ).json()
    page_three = client.get(
        "/api/v1/dashboard/recent-activities?limit=100&offset=200", headers=admin
    ).json()
    ids_one = [item["id"] for item in page_one["items"]]
    ids_two = [item["id"] for item in page_two["items"]]
    ids_three = [item["id"] for item in page_three["items"]]
    assert len(ids_one) == 100
    assert len(ids_two) == min(100, admin_total - 100)
    assert len(ids_three) == max(0, admin_total - 200)
    assert set(ids_one).isdisjoint(ids_two)
    assert set(ids_one).isdisjoint(ids_three)
    assert set(ids_two).isdisjoint(ids_three)
    assert min(ids_one) > max(ids_two or [0])
    assert min(ids_two or [0]) > max(ids_three or [0])
    assert page_one["total"] == page_two["total"] == page_three["total"] == admin_total

    viewer_page = client.get(
        "/api/v1/dashboard/recent-activities?limit=100&offset=0", headers=viewer
    ).json()
    assert len(viewer_page["items"]) == 100
    assert all(
        item["robot_uid"] != robot_b["robot_uid"] for item in viewer_page["items"]
    )
    assert robot_b["robot_uid"] not in str(viewer_page)
