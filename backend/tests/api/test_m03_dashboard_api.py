"""Functional API tests for M03 Main Dashboard."""

from __future__ import annotations

from datetime import datetime, timedelta

from sqlalchemy import select

from app.database.base import utcnow
from app.models.device import Device
from tests.conftest import PASSWORD, auth_headers, login


def _token(client, username):
    response = login(client, username)
    assert response.status_code == 200, response.text
    return auth_headers(response.json()["access_token"])


def _robot(client, admin, name="Rover One", **overrides):
    payload = {"name": name, "current_password": PASSWORD}
    payload.update(overrides)
    response = client.post("/api/v1/robots", headers=admin, json=payload)
    assert response.status_code == 201, response.text
    return response.json()


def _device(client, admin, name="Node One", robot_uid=None, **overrides):
    payload = {"name": name, "current_password": PASSWORD}
    if robot_uid is not None:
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
    return response.json()


def _assign(client, admin, robot_uid, user_id):
    response = client.post(
        f"/api/v1/robots/{robot_uid}/users",
        headers=admin,
        json={"user_id": user_id, "current_password": PASSWORD},
    )
    assert response.status_code == 201, response.text


def test_empty_dashboard_reports_zero_and_unavailable_sources(client, seed_users):
    viewer = _token(client, "vieweruser")
    response = client.get("/api/v1/dashboard/summary", headers=viewer)
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["scope"]["username"] == "vieweruser"
    assert body["scope"]["role"] == "viewer"
    assert body["scope"]["access_scope"] == "assigned_robots"
    counts = body["counts"]
    assert counts["robots_total"] == 0
    assert counts["devices_total"] == 0
    assert counts["robots_online"] == 0
    assert counts["devices_online"] == 0
    # Unavailable data is null, never a fabricated zero.
    assert counts["farms_total"] is None
    assert counts["monitored_area_hectares"] is None
    assert counts["active_alerts"] is None
    sources = {item["module"]: item for item in body["data_sources"]}
    assert sources["M01"]["status"] == "available"
    assert sources["M02"]["status"] == "available"
    assert sources["M04"]["status"] == "available"
    assert sources["M05"]["status"] == "available"
    for module in ("M07", "M08", "M09", "M10", "M13", "M17"):
        assert sources[module]["status"] == "not_integrated"
        assert sources[module]["reason"]
    assert sources["farm_registry"]["status"] == "not_integrated"
    assert body["generated_at"]


def test_summary_robot_and_device_overview_from_m02(
    client, seed_users, db_factory
):
    admin = _token(client, "adminuser")
    robot_a = _robot(client, admin, name="Rover A")
    robot_b = _robot(client, admin, name="Rover B")
    device_a = _device(client, admin, name="Node A", robot_uid=robot_a["robot_uid"])
    device_b = _device(client, admin, name="Node B", robot_uid=robot_b["robot_uid"])
    device_c = _device(client, admin, name="Loose Node")
    _heartbeat(client, device_a["device_id"], device_a["device_secret"], "msg-dash-0001")

    summary = client.get("/api/v1/dashboard/summary", headers=admin)
    assert summary.status_code == 200, summary.text
    body = summary.json()
    assert body["scope"]["access_scope"] == "all"
    counts = body["counts"]
    assert counts["robots_total"] == 2
    assert counts["robots_active"] == 2
    assert counts["robots_inactive"] == 0
    assert counts["robots_online"] == 1
    assert counts["robots_offline"] == 1
    assert counts["devices_total"] == 3
    assert counts["devices_active"] == 3
    assert counts["devices_online"] == 1
    assert counts["devices_offline"] == 2
    sources = {item["module"]: item for item in body["data_sources"]}
    assert sources["M02"]["last_updated"] is not None

    robots = client.get("/api/v1/dashboard/robot-overview", headers=admin)
    assert robots.status_code == 200, robots.text
    robot_body = robots.json()
    assert robot_body["total"] == 2
    assert robot_body["farm_registry"]["status"] == "not_integrated"
    by_uid = {item["robot_uid"]: item for item in robot_body["items"]}
    item_a = by_uid[robot_a["robot_uid"]]
    assert item_a["online"] is True
    assert item_a["connectivity_status"] == "online"
    assert item_a["assigned_farm"] is None
    assert item_a["farm_assignment_status"] == "not_integrated"
    assert item_a["last_communication_at"] is not None
    assert len(item_a["associated_devices"]) == 1
    assert item_a["associated_devices"][0]["online"] is True
    item_b = by_uid[robot_b["robot_uid"]]
    assert item_b["online"] is False
    assert item_b["last_communication_at"] is None
    assert item_b["associated_devices"][0]["online"] is False
    assert item_b["associated_devices"][0]["last_seen_at"] is None

    devices = client.get("/api/v1/dashboard/device-overview", headers=admin)
    assert devices.status_code == 200, devices.text
    device_body = devices.json()
    assert device_body["total"] == 3
    device_by_id = {item["device_id"]: item for item in device_body["items"]}
    online = device_by_id[device_a["device_id"]]
    assert online["online"] is True
    assert online["communication_health"] == "online"
    assert online["associated_robot"]["robot_uid"] == robot_a["robot_uid"]
    assert online["last_heartbeat_at"] is not None
    never_seen = device_by_id[device_b["device_id"]]
    assert never_seen["online"] is False
    assert never_seen["communication_health"] == "no_heartbeat"
    assert never_seen["last_heartbeat_at"] is None
    loose = device_by_id[device_c["device_id"]]
    assert loose["associated_robot"] is None

    # A stale heartbeat turns the device and its robot offline.
    with db_factory() as session:
        stored = session.scalars(
            select(Device).where(Device.device_id == device_a["device_id"])
        ).one()
        stored.last_seen_at = utcnow() - timedelta(seconds=60)
        session.commit()
    devices = client.get("/api/v1/dashboard/device-overview", headers=admin).json()
    stale = {item["device_id"]: item for item in devices["items"]}[device_a["device_id"]]
    assert stale["online"] is False
    assert stale["connectivity_status"] == "offline"
    assert stale["communication_health"] == "stale"
    counts = client.get("/api/v1/dashboard/summary", headers=admin).json()["counts"]
    assert counts["devices_online"] == 0
    assert counts["robots_online"] == 0


def test_device_overview_filters_and_pagination(client, seed_users, db_factory):
    admin = _token(client, "adminuser")
    robot = _robot(client, admin, name="Filter Rover")
    device_a = _device(client, admin, name="Alpha Node", robot_uid=robot["robot_uid"])
    device_b = _device(
        client,
        admin,
        name="Beta Simulator",
        robot_uid=robot["robot_uid"],
        device_type="simulator",
    )
    _heartbeat(client, device_a["device_id"], device_a["device_secret"], "msg-filter-0001")

    page = client.get(
        "/api/v1/dashboard/device-overview?limit=1&offset=1", headers=admin
    )
    assert page.status_code == 200, page.text
    body = page.json()
    assert body["limit"] == 1 and body["offset"] == 1
    assert body["total"] == 2
    assert len(body["items"]) == 1

    online = client.get(
        "/api/v1/dashboard/device-overview?online=true", headers=admin
    ).json()
    assert online["total"] == 1
    assert online["items"][0]["device_id"] == device_a["device_id"]
    offline = client.get(
        "/api/v1/dashboard/device-overview?online=false", headers=admin
    ).json()
    assert offline["total"] == 1
    assert offline["items"][0]["device_id"] == device_b["device_id"]

    simulator = client.get(
        "/api/v1/dashboard/device-overview?device_type=simulator", headers=admin
    ).json()
    assert simulator["total"] == 1
    assert simulator["items"][0]["device_id"] == device_b["device_id"]
    search = client.get(
        "/api/v1/dashboard/device-overview?search=Alpha", headers=admin
    ).json()
    assert search["total"] == 1
    assert search["items"][0]["device_id"] == device_a["device_id"]

    # Inactive devices are reported as disabled, never online.
    disabled = client.patch(
        f"/api/v1/devices/{device_a['device_id']}/status",
        headers=admin,
        json={"status": "inactive", "current_password": PASSWORD},
    )
    assert disabled.status_code == 200, disabled.text
    disabled_list = client.get(
        "/api/v1/dashboard/device-overview?status=inactive", headers=admin
    ).json()
    assert disabled_list["total"] == 1
    assert disabled_list["items"][0]["online"] is False
    assert disabled_list["items"][0]["communication_health"] == "disabled"
    assert disabled_list["items"][0]["associated_robot"] is None

    robots = client.get(
        "/api/v1/dashboard/robot-overview?limit=1&offset=0&status=active", headers=admin
    )
    assert robots.status_code == 200
    assert robots.json()["total"] == 1
    assert robots.json()["items"][0]["operational_status"] == "idle"


def test_farm_overview_returns_own_profile_and_unavailable_registry(
    client, seed_users
):
    viewer = _token(client, "vieweruser")
    response = client.get("/api/v1/dashboard/farm-overview", headers=viewer)
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["farmer"]["username"] == "vieweruser"
    assert body["farmer"]["role"] == "viewer"
    assert body["farmer"]["account_status"] == "active"
    assert body["farmer"]["email"] == "vieweruser@example.test"
    assert body["farms"] == []
    assert body["total"] is None
    assert body["farm_registry"]["status"] == "not_integrated"
    assert body["access_scope"] == "assigned_robots"
    assert "password_hash" not in response.text
    assert "adminuser" not in response.text

    admin = _token(client, "adminuser")
    admin_body = client.get("/api/v1/dashboard/farm-overview", headers=admin).json()
    assert admin_body["farmer"]["username"] == "adminuser"
    assert admin_body["access_scope"] == "all"


def test_unimplemented_overviews_are_explicit_and_never_fabricated(
    client, seed_users
):
    viewer = _token(client, "vieweruser")
    soil = client.get("/api/v1/dashboard/soil-overview", headers=viewer)
    assert soil.status_code == 200, soil.text
    soil_body = soil.json()
    assert soil_body["integration"]["module"] == "M04"
    assert soil_body["integration"]["status"] == "available"
    assert soil_body["latest_readings"] == []
    assert soil_body["total"] == 0

    environment = client.get(
        "/api/v1/dashboard/environment-overview", headers=viewer
    )
    assert environment.status_code == 200, environment.text
    environment_body = environment.json()
    assert environment_body["integration"]["module"] == "M05"
    assert environment_body["integration"]["status"] == "available"
    assert environment_body["latest_readings"] == []
    assert environment_body["total"] == 0

    expectations = {
        "irrigation-overview": ("integration", "M08"),
        "water-overview": ("integration", "M09"),
        "power-overview": ("integration", "M10"),
        "location-overview": ("integration", "M07"),
    }
    for path, (key, module) in expectations.items():
        response = client.get(f"/api/v1/dashboard/{path}", headers=viewer)
        assert response.status_code == 200, (path, response.text)
        body = response.json()
        assert body[key]["module"] == module
        assert body[key]["status"] == "not_integrated"
        assert body[key]["reason"]
        assert "latest_readings" not in body or body["latest_readings"] == []
        assert body.get("robot_locations", []) == []
        assert body.get("location_available", False) is False
        for field in (
            "tank_level_percent",
            "flow_rate_liters_per_minute",
            "battery_percentage",
            "battery_voltage",
            "farm_latitude",
            "farm_longitude",
            "pump_status",
            "irrigation_system_status",
        ):
            if field in body:
                assert body[field] is None
        assert "total" not in body or body["total"] is None

    alerts = client.get("/api/v1/dashboard/alerts-overview", headers=viewer)
    assert alerts.status_code == 200, alerts.text
    alert_body = alerts.json()
    assert [item["module"] for item in alert_body["integrations"]] == ["M13", "M17"]
    assert all(
        item["status"] == "not_integrated" for item in alert_body["integrations"]
    )
    assert alert_body["items"] == []
    assert alert_body["total"] is None
    assert alert_body["active_alerts"] is None
    assert alert_body["critical_warnings"] is None

    filtered = client.get(
        "/api/v1/dashboard/alerts-overview?severity=critical&status=active&limit=5",
        headers=viewer,
    )
    assert filtered.status_code == 200
    for bad in (
        "/api/v1/dashboard/alerts-overview?severity=urgent",
        "/api/v1/dashboard/alerts-overview?status=open",
        "/api/v1/dashboard/alerts-overview?limit=0",
        "/api/v1/dashboard/alerts-overview?limit=101",
        "/api/v1/dashboard/alerts-overview?offset=-1",
    ):
        assert client.get(bad, headers=viewer).status_code == 422, bad


def test_recent_activities_safe_summary_filters_and_pagination(client, seed_users):
    admin = _token(client, "adminuser")
    robot = _robot(client, admin, name="Activity Rover")
    device = _device(client, admin, name="Activity Node", robot_uid=robot["robot_uid"])
    rotated = client.post(
        f"/api/v1/devices/{device['device_id']}/credentials/rotate",
        headers=admin,
        json={"current_password": PASSWORD},
    )
    assert rotated.status_code == 200, rotated.text
    disabled = client.patch(
        f"/api/v1/devices/{device['device_id']}/status",
        headers=admin,
        json={"status": "inactive", "current_password": PASSWORD},
    )
    assert disabled.status_code == 200, disabled.text

    response = client.get("/api/v1/dashboard/recent-activities", headers=admin)
    assert response.status_code == 200, response.text
    body = response.json()
    event_types = [item["event_type"] for item in body["items"]]
    assert "robot_registered" in event_types
    assert "device_registered" in event_types
    assert "device_associated" in event_types
    assert "device_credential_rotated" in event_types
    assert "device_status_changed" in event_types
    assert "device_association_released" in event_types
    # Auth/session noise and sensitive events are excluded from the feed.
    assert "login_success" not in event_types
    assert "token_refreshed" not in event_types
    assert "device_auth_failed" not in event_types
    ids = [item["id"] for item in body["items"]]
    assert ids == sorted(ids, reverse=True)
    assert body["total"] >= len(ids)
    first = body["items"][0]
    assert first["summary"]
    assert first["occurred_at"]
    assert "metadata_json" not in response.text
    assert device["device_secret"] not in response.text
    assert rotated.json()["device_secret"] not in response.text
    assert "secret_hash" not in response.text
    assert "password" not in response.text.lower()
    assert body["limit"] == 20 and body["offset"] == 0

    page_one = client.get(
        "/api/v1/dashboard/recent-activities?limit=2&offset=0", headers=admin
    ).json()
    page_two = client.get(
        "/api/v1/dashboard/recent-activities?limit=2&offset=2", headers=admin
    ).json()
    assert len(page_one["items"]) == 2
    assert {item["id"] for item in page_one["items"]}.isdisjoint(
        {item["id"] for item in page_two["items"]}
    )

    filtered = client.get(
        "/api/v1/dashboard/recent-activities?event_type=robot_registered",
        headers=admin,
    ).json()
    assert filtered["total"] == 1
    assert filtered["items"][0]["event_type"] == "robot_registered"
    assert filtered["items"][0]["robot_uid"] == robot["robot_uid"]
    assert filtered["items"][0]["category"] == "robot"
    assert filtered["items"][0]["actor_username"] == "adminuser"
    assert robot["robot_uid"] in filtered["items"][0]["summary"]

    credentials = client.get(
        "/api/v1/dashboard/recent-activities?category=credential", headers=admin
    ).json()
    assert credentials["total"] == 1
    assert credentials["items"][0]["event_type"] == "device_credential_rotated"
    assert credentials["items"][0]["device_id"] == device["device_id"]

    for bad in (
        "/api/v1/dashboard/recent-activities?limit=0",
        "/api/v1/dashboard/recent-activities?limit=101",
        "/api/v1/dashboard/recent-activities?offset=-1",
        "/api/v1/dashboard/recent-activities?event_type=login_success",
        "/api/v1/dashboard/recent-activities?category=security",
    ):
        assert client.get(bad, headers=admin).status_code == 422, bad


def test_dashboard_timestamps_are_iso_utc(client, seed_users):
    admin = _token(client, "adminuser")
    response = client.get("/api/v1/dashboard/summary", headers=admin)
    assert response.status_code == 200
    generated = datetime.fromisoformat(
        response.json()["generated_at"].replace("Z", "+00:00")
    )
    assert generated.tzinfo is not None
    assert generated.utcoffset() == timedelta(0)
