"""Security tests for M03: authentication, authorization, isolation and limits."""

from __future__ import annotations

from app.core.rate_limit import dashboard_rate_limiter
from tests.conftest import PASSWORD, auth_headers, login

DASHBOARD_PATHS = [
    "/api/v1/dashboard/summary",
    "/api/v1/dashboard/farm-overview",
    "/api/v1/dashboard/robot-overview",
    "/api/v1/dashboard/device-overview",
    "/api/v1/dashboard/soil-overview",
    "/api/v1/dashboard/environment-overview",
    "/api/v1/dashboard/irrigation-overview",
    "/api/v1/dashboard/water-overview",
    "/api/v1/dashboard/power-overview",
    "/api/v1/dashboard/location-overview",
    "/api/v1/dashboard/alerts-overview",
    "/api/v1/dashboard/recent-activities",
]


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


def _device(client, admin, name, robot_uid=None):
    payload = {"name": name, "current_password": PASSWORD}
    if robot_uid:
        payload["robot_uid"] = robot_uid
    response = client.post("/api/v1/devices", headers=admin, json=payload)
    assert response.status_code == 201, response.text
    return response.json()


def _assign(client, admin, robot_uid, user_id):
    response = client.post(
        f"/api/v1/robots/{robot_uid}/users",
        headers=admin,
        json={"user_id": user_id, "current_password": PASSWORD},
    )
    assert response.status_code == 201, response.text


def test_all_dashboard_routes_require_valid_token(client, seed_users):
    for path in DASHBOARD_PATHS:
        response = client.get(path)
        assert response.status_code == 401, (path, response.text)
        assert response.json() == {"error": "unauthorized"}
        bad = client.get(path, headers={"Authorization": "Bearer not-a-token"})
        assert bad.status_code == 401, (path, bad.text)
    assert client.post("/api/v1/dashboard/summary").status_code == 405


def test_dashboard_requires_dashboard_view_permission(client, seed_users):
    admin = _token(client, "adminuser")
    viewer = _token(client, "vieweruser")
    assert client.get("/api/v1/dashboard/summary", headers=viewer).status_code == 200

    roles = client.get("/api/v1/roles", headers=admin).json()["items"]
    viewer_role = next(item for item in roles if item["name"] == "viewer")
    current = client.get(
        f"/api/v1/roles/{viewer_role['id']}/permissions", headers=admin
    ).json()["permissions"]
    assert "dashboard:view" in current
    reduced = [name for name in current if name != "dashboard:view"]
    updated = client.put(
        f"/api/v1/roles/{viewer_role['id']}/permissions",
        headers=admin,
        json={"permissions": reduced, "current_password": PASSWORD},
    )
    assert updated.status_code == 200, updated.text
    assert "dashboard:view" not in updated.json()["permissions"]

    for path in DASHBOARD_PATHS:
        denied = client.get(path, headers=viewer)
        assert denied.status_code == 403, (path, denied.text)
        assert denied.json() == {"error": "forbidden"}

    restored = client.put(
        f"/api/v1/roles/{viewer_role['id']}/permissions",
        headers=admin,
        json={"permissions": current, "current_password": PASSWORD},
    )
    assert restored.status_code == 200
    assert client.get("/api/v1/dashboard/summary", headers=viewer).status_code == 200


def test_non_admin_sees_only_assigned_robots_and_devices(client, seed_users, db_factory):
    admin = _token(client, "adminuser")
    viewer = _token(client, "vieweruser")
    operator = _token(client, "operatoruser")
    robot_a = _robot(client, admin, "Farm A Rover")
    robot_b = _robot(client, admin, "Farm B Rover")
    device_a = _device(client, admin, "Farm A Node", robot_a["robot_uid"])
    device_b = _device(client, admin, "Farm B Node", robot_b["robot_uid"])
    device_c = _device(client, admin, "Unassigned Node")
    _assign(client, admin, robot_a["robot_uid"], seed_users["viewer"]["id"])
    _assign(client, admin, robot_b["robot_uid"], seed_users["operator"]["id"])

    summary = client.get("/api/v1/dashboard/summary", headers=viewer)
    assert summary.status_code == 200, summary.text
    counts = summary.json()["counts"]
    assert counts["robots_total"] == 1
    assert counts["devices_total"] == 1
    assert summary.json()["scope"]["access_scope"] == "assigned_robots"

    robots = client.get("/api/v1/dashboard/robot-overview", headers=viewer)
    assert robots.status_code == 200
    robot_items = robots.json()["items"]
    assert [item["robot_uid"] for item in robot_items] == [robot_a["robot_uid"]]
    assert robots.json()["total"] == 1
    assert robot_b["robot_uid"] not in robots.text

    devices = client.get("/api/v1/dashboard/device-overview", headers=viewer)
    assert devices.status_code == 200
    assert [item["device_id"] for item in devices.json()["items"]] == [
        device_a["device_id"]
    ]
    assert devices.json()["total"] == 1
    assert device_b["device_id"] not in devices.text
    assert device_c["device_id"] not in devices.text

    # Filters and search cannot widen the scope or reveal other objects.
    forbidden_search = client.get(
        "/api/v1/dashboard/device-overview?search=Farm B", headers=viewer
    )
    assert forbidden_search.status_code == 200
    assert forbidden_search.json()["total"] == 0
    forbidden_robot = client.get(
        "/api/v1/dashboard/robot-overview?search=Farm+B", headers=viewer
    )
    assert forbidden_robot.status_code == 200
    assert forbidden_robot.json()["total"] == 0
    # Admin filters also cannot return forbidden objects to a viewer by ID leak.
    assert (
        client.get(
            "/api/v1/dashboard/device-overview?device_type=rover&status=active",
            headers=viewer,
        ).json()["total"]
        == 1
    )

    operator_devices = client.get(
        "/api/v1/dashboard/device-overview", headers=operator
    ).json()
    assert [item["device_id"] for item in operator_devices["items"]] == [
        device_b["device_id"]
    ]

    # Admin sees the full set.
    admin_summary = client.get("/api/v1/dashboard/summary", headers=admin).json()
    assert admin_summary["counts"]["robots_total"] == 2
    assert admin_summary["counts"]["devices_total"] == 3
    assert admin_summary["scope"]["access_scope"] == "all"

    # Farm overview shows only the caller's own profile.
    viewer_farm = client.get("/api/v1/dashboard/farm-overview", headers=viewer)
    assert viewer_farm.status_code == 200
    assert viewer_farm.json()["farmer"]["username"] == "vieweruser"
    assert "adminuser" not in viewer_farm.text
    assert "operatoruser" not in viewer_farm.text
    operator_farm = client.get("/api/v1/dashboard/farm-overview", headers=operator)
    assert operator_farm.json()["farmer"]["username"] == "operatoruser"
    assert "vieweruser" not in operator_farm.text


def test_activity_feed_is_scoped_and_does_not_leak_secrets(client, seed_users):
    admin = _token(client, "adminuser")
    viewer = _token(client, "vieweruser")
    operator = _token(client, "operatoruser")
    robot_a = _robot(client, admin, "Feed A Rover")
    robot_b = _robot(client, admin, "Feed B Rover")
    device_a = _device(client, admin, "Feed A Node", robot_a["robot_uid"])
    device_b = _device(client, admin, "Feed B Node", robot_b["robot_uid"])
    _assign(client, admin, robot_a["robot_uid"], seed_users["viewer"]["id"])
    _assign(client, admin, robot_b["robot_uid"], seed_users["operator"]["id"])
    rotated = client.post(
        f"/api/v1/devices/{device_a['device_id']}/credentials/rotate",
        headers=admin,
        json={"current_password": PASSWORD},
    )
    assert rotated.status_code == 200, rotated.text
    secret_a = rotated.json()["device_secret"]
    secret_b = device_b["device_secret"]

    viewer_activity = client.get(
        "/api/v1/dashboard/recent-activities?limit=100", headers=viewer
    )
    assert viewer_activity.status_code == 200, viewer_activity.text
    text = viewer_activity.text
    assert robot_a["robot_uid"] in text
    assert device_a["device_id"] in text
    assert robot_b["robot_uid"] not in text
    assert device_b["device_id"] not in text
    assert secret_a not in text
    assert secret_b not in text
    assert device_a["device_secret"] not in text
    event_types = [item["event_type"] for item in viewer_activity.json()["items"]]
    assert "robot_registered" in event_types
    assert "device_credential_rotated" in event_types
    assert "device_auth_failed" not in event_types
    assert "login_success" not in event_types

    operator_activity = client.get(
        "/api/v1/dashboard/recent-activities?limit=100", headers=operator
    )
    assert operator_activity.status_code == 200
    assert robot_b["robot_uid"] in operator_activity.text
    assert robot_a["robot_uid"] not in operator_activity.text
    assert device_a["device_id"] not in operator_activity.text
    assert secret_b not in operator_activity.text

    # A user with no robot assignment sees no robot/device events.
    created = client.post(
        "/api/v1/users",
        headers=admin,
        json={
            "username": "farmer2",
            "email": "farmer2@example.com",
            "full_name": "Second Farmer",
            "password": PASSWORD,
            "role": "viewer",
        },
    )
    assert created.status_code == 201, created.text
    farmer2 = _token(client, "farmer2")
    other = client.get(
        "/api/v1/dashboard/recent-activities?limit=100", headers=farmer2
    ).json()
    assert all(item["robot_uid"] is None for item in other["items"])
    assert all(item["device_id"] is None for item in other["items"])
    assert robot_a["robot_uid"] not in client.get(
        "/api/v1/dashboard/recent-activities?limit=100", headers=farmer2
    ).text

    # Removing the assignment also removes robot/device events from the feed.
    removed = client.request(
        "DELETE",
        f"/api/v1/robots/{robot_a['robot_uid']}/users/{seed_users['viewer']['id']}",
        headers=admin,
        json={"current_password": PASSWORD},
    )
    assert removed.status_code == 200, removed.text
    after_removal = client.get(
        "/api/v1/dashboard/recent-activities?limit=100", headers=viewer
    ).json()
    # Only the removal event about the viewer remains; earlier robot/device
    # events for the unassigned robot and its device are no longer visible.
    for item in after_removal["items"]:
        if item["robot_uid"] == robot_a["robot_uid"]:
            assert item["event_type"] in ("robot_user_removed", "robot_user_assigned")
            assert item["target_user_id"] == seed_users["viewer"]["id"]
        assert item["device_id"] != device_a["device_id"]
    assert not any(
        item["event_type"] in (
            "robot_registered",
            "device_registered",
            "device_associated",
            "device_credential_rotated",
        )
        for item in after_removal["items"]
    )


def test_dashboard_responses_do_not_expose_secrets(client, seed_users):
    admin = _token(client, "adminuser")
    viewer = _token(client, "vieweruser")
    robot = _robot(client, admin, "Secret Check Rover")
    device = _device(client, admin, "Secret Check Node", robot["robot_uid"])
    _assign(client, admin, robot["robot_uid"], seed_users["viewer"]["id"])
    secret = device["device_secret"]
    rotated = client.post(
        f"/api/v1/devices/{device['device_id']}/credentials/rotate",
        headers=admin,
        json={"current_password": PASSWORD},
    )
    new_secret = rotated.json()["device_secret"]

    texts = []
    for headers in (admin, viewer):
        for path in DASHBOARD_PATHS:
            response = client.get(path, headers=headers)
            assert response.status_code == 200, (path, response.text)
            texts.append(response.text)
    combined = "\n".join(texts)
    assert secret not in combined
    assert new_secret not in combined
    for marker in (
        "password_hash",
        "secret_hash",
        "device_secret",
        "configuration_json",
        "metadata_json",
        "X-Device-Secret",
        "access_token",
        "refresh_token",
    ):
        assert marker not in combined, marker


def test_dashboard_rate_limit_per_user(client, seed_users, monkeypatch):
    from app.core.config import get_settings

    settings = get_settings().model_copy(
        update={"dashboard_rate_limit_per_minute": 2}
    )
    monkeypatch.setattr("app.core.rate_limit.get_settings", lambda: settings)
    dashboard_rate_limiter.reset()
    viewer = _token(client, "vieweruser")
    operator = _token(client, "operatoruser")
    assert client.get("/api/v1/dashboard/summary", headers=viewer).status_code == 200
    assert client.get("/api/v1/dashboard/farm-overview", headers=viewer).status_code == 200
    limited = client.get("/api/v1/dashboard/robot-overview", headers=viewer)
    assert limited.status_code == 429
    assert limited.json() == {"error": "rate_limited"}
    assert "Retry-After" in limited.headers
    # The limit is per authenticated user, not global.
    assert client.get("/api/v1/dashboard/summary", headers=operator).status_code == 200
    dashboard_rate_limiter.reset()
