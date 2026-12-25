"""Security tests for M05: authentication, authorization, isolation and limits."""

from __future__ import annotations

from datetime import datetime, timezone

from app.core.rate_limit import environment_ingest_rate_limiter, environment_read_rate_limiter
from tests.conftest import PASSWORD, auth_headers, login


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


def _assign(client, admin, robot_uid, user_id):
    response = client.post(
        f"/api/v1/robots/{robot_uid}/users",
        headers=admin,
        json={"user_id": user_id, "current_password": PASSWORD},
    )
    assert response.status_code == 201, response.text


def _telemetry(client, device_id, secret, msg_id, *, expect=200):
    payload = {
        "schema_version": "1",
        "msg_id": msg_id,
        "ts": datetime.now(timezone.utc).isoformat(),
        "source": "measured",
        "temperature_c": 27.0,
        "humidity_percent": 60.0,
        "rain_status": "dry",
    }
    response = client.post(
        f"/api/v1/devices/{device_id}/environment-telemetry",
        headers={"X-Device-Id": device_id, "X-Device-Secret": secret},
        json=payload,
    )
    assert response.status_code == expect, response.text
    return response


def test_environment_routes_require_token_and_permission(client, seed_users):
    admin = _token(client, "adminuser")
    viewer = _token(client, "vieweruser")
    robot = _robot(client, admin, "Auth Env Rover")
    device = _device(client, admin, "Auth Env Node", robot["robot_uid"])
    _assign(client, admin, robot["robot_uid"], seed_users["viewer"]["id"])
    paths = [
        "/api/v1/environment/latest",
        f"/api/v1/devices/{device['device_id']}/environment/readings",
        f"/api/v1/devices/{device['device_id']}/environment/thresholds",
    ]
    for path in paths:
        response = client.get(path)
        assert response.status_code == 401, (path, response.text)
        assert response.json() == {"error": "unauthorized"}
        bad = client.get(path, headers={"Authorization": "Bearer not-a-token"})
        assert bad.status_code == 401
    assert client.post("/api/v1/environment/latest").status_code == 405

    roles = client.get("/api/v1/roles", headers=admin).json()["items"]
    viewer_role = next(item for item in roles if item["name"] == "viewer")
    current = client.get(
        f"/api/v1/roles/{viewer_role['id']}/permissions", headers=admin
    ).json()["permissions"]
    reduced = [name for name in current if name != "dashboard:view"]
    updated = client.put(
        f"/api/v1/roles/{viewer_role['id']}/permissions",
        headers=admin,
        json={"permissions": reduced, "current_password": PASSWORD},
    )
    assert updated.status_code == 200
    for path in (
        "/api/v1/environment/latest",
        f"/api/v1/devices/{device['device_id']}/environment/thresholds",
    ):
        denied = client.get(path, headers=viewer)
        assert denied.status_code == 403, (path, denied.text)
        assert denied.json() == {"error": "forbidden"}
    assert (
        client.get(
            f"/api/v1/devices/{device['device_id']}/environment/readings",
            headers=viewer,
        ).status_code
        == 200
    )
    reduced_history = [name for name in reduced if name != "history:view"]
    client.put(
        f"/api/v1/roles/{viewer_role['id']}/permissions",
        headers=admin,
        json={"permissions": reduced_history, "current_password": PASSWORD},
    )
    assert (
        client.get(
            f"/api/v1/devices/{device['device_id']}/environment/readings",
            headers=viewer,
        ).status_code
        == 403
    )
    restored = client.put(
        f"/api/v1/roles/{viewer_role['id']}/permissions",
        headers=admin,
        json={"permissions": current, "current_password": PASSWORD},
    )
    assert restored.status_code == 200
    assert client.get("/api/v1/environment/latest", headers=viewer).status_code == 200


def test_environment_writes_require_admin_and_reauthentication(client, seed_users):
    admin = _token(client, "adminuser")
    operator = _token(client, "operatoruser")
    viewer = _token(client, "vieweruser")
    device = _device(client, admin, "Write Env Node")
    path = f"/api/v1/devices/{device['device_id']}/environment/thresholds"
    payload = {
        "temperature_min_c": 15,
        "temperature_max_c": 30,
        "current_password": PASSWORD,
    }
    for headers in (operator, viewer):
        response = client.put(path, headers=headers, json=payload)
        assert response.status_code == 403
        assert response.json()["error"] == "forbidden"
    missing = client.put(
        path, headers=admin, json={"temperature_min_c": 15}
    )
    assert missing.status_code == 422
    wrong = client.put(
        path,
        headers=admin,
        json={"temperature_min_c": 15, "current_password": "WrongPass!2026"},
    )
    assert wrong.status_code == 403
    assert wrong.json()["error"] == "reauthentication_failed"
    ok = client.put(path, headers=admin, json=payload)
    assert ok.status_code == 200, ok.text


def test_environment_device_auth_and_secret_hiding(client, seed_users):
    admin = _token(client, "adminuser")
    device = _device(client, admin, "Env Secret Node")
    device_id = device["device_id"]
    secret = device["device_secret"]
    for headers in (
        {},
        {"X-Device-Id": device_id},
        {"X-Device-Secret": secret},
        {"X-Device-Id": device_id, "X-Device-Secret": "wrong-secret"},
        {"X-Device-Id": "dev-otherdevice01", "X-Device-Secret": secret},
    ):
        response = client.post(
            f"/api/v1/devices/{device_id}/environment-telemetry",
            headers=headers,
            json={
                "schema_version": "1",
                "msg_id": "msg-env-sec-0001",
                "ts": datetime.now(timezone.utc).isoformat(),
                "source": "measured",
                "temperature_c": 25.0,
            },
        )
        assert response.status_code == 401, (headers, response.text)
        assert response.json() == {"error": "invalid_device_credentials"}
        assert secret not in response.text
        assert "traceback" not in response.text.lower()
    ok = _telemetry(client, device_id, secret, "msg-env-sec-0002")
    assert secret not in ok.text
    combined = "\n".join(
        client.get(path, headers=admin).text
        for path in (
            "/api/v1/environment/latest",
            f"/api/v1/devices/{device_id}/environment/readings",
            f"/api/v1/devices/{device_id}/environment/thresholds",
        )
    )
    assert secret not in combined
    for marker in (
        "password_hash",
        "secret_hash",
        "device_secret",
        "configuration_json",
        "metadata_json",
        "access_token",
        "refresh_token",
    ):
        assert marker not in combined, marker


def test_environment_object_scope_blocks_other_users(client, seed_users):
    admin = _token(client, "adminuser")
    viewer = _token(client, "vieweruser")
    operator = _token(client, "operatoruser")
    robot_a = _robot(client, admin, "Scope Env A")
    robot_b = _robot(client, admin, "Scope Env B")
    device_a = _device(client, admin, "Scope Env Node A", robot_a["robot_uid"])
    device_b = _device(client, admin, "Scope Env Node B", robot_b["robot_uid"])
    device_c = _device(client, admin, "Scope Env Loose Node")
    _assign(client, admin, robot_a["robot_uid"], seed_users["viewer"]["id"])
    _assign(client, admin, robot_b["robot_uid"], seed_users["operator"]["id"])
    _telemetry(client, device_a["device_id"], device_a["device_secret"], "msg-env-scope-0001")
    _telemetry(client, device_b["device_id"], device_b["device_secret"], "msg-env-scope-0002")
    _telemetry(client, device_c["device_id"], device_c["device_secret"], "msg-env-scope-0003")

    viewer_latest = client.get("/api/v1/environment/latest", headers=viewer)
    assert viewer_latest.status_code == 200
    assert [item["device_id"] for item in viewer_latest.json()["items"]] == [
        device_a["device_id"]
    ]
    assert device_b["device_id"] not in viewer_latest.text
    assert device_c["device_id"] not in viewer_latest.text
    operator_latest = client.get("/api/v1/environment/latest", headers=operator)
    assert [item["device_id"] for item in operator_latest.json()["items"]] == [
        device_b["device_id"]
    ]
    viewer_overview = client.get(
        "/api/v1/dashboard/environment-overview", headers=viewer
    )
    assert [
        item["device_id"] for item in viewer_overview.json()["latest_readings"]
    ] == [device_a["device_id"]]
    for path in (
        f"/api/v1/devices/{device_b['device_id']}/environment/readings",
        f"/api/v1/devices/{device_b['device_id']}/environment/thresholds",
        f"/api/v1/devices/{device_c['device_id']}/environment/readings",
    ):
        denied = client.get(path, headers=viewer)
        assert denied.status_code == 404, (path, denied.text)
        assert device_b["device_id"] not in denied.text
    admin_latest = client.get("/api/v1/environment/latest?limit=100", headers=admin).json()
    assert admin_latest["total"] == 3
    scoped = client.get(
        "/api/v1/environment/latest?limit=100&offset=0", headers=viewer
    ).json()
    assert scoped["total"] == 1


def test_environment_rate_limits(client, seed_users, monkeypatch):
    admin = _token(client, "adminuser")
    viewer = _token(client, "vieweruser")
    operator = _token(client, "operatoruser")
    device = _device(client, admin, "Rate Env Node")
    device_id = device["device_id"]
    secret = device["device_secret"]
    from app.core.config import get_settings

    settings = get_settings().model_copy(
        update={
            "environment_ingest_rate_limit_per_minute": 1,
            "environment_rate_limit_per_minute": 1,
        }
    )
    monkeypatch.setattr("app.core.rate_limit.get_settings", lambda: settings)
    environment_ingest_rate_limiter.reset()
    environment_read_rate_limiter.reset()
    _telemetry(client, device_id, secret, "msg-env-rate-0001")
    limited = _telemetry(client, device_id, secret, "msg-env-rate-0002", expect=429)
    assert limited.json() == {"error": "rate_limited"}
    assert "Retry-After" in limited.headers
    assert client.get("/api/v1/environment/latest", headers=viewer).status_code == 200
    read_limited = client.get("/api/v1/environment/latest", headers=viewer)
    assert read_limited.status_code == 429
    assert read_limited.json() == {"error": "rate_limited"}
    assert "Retry-After" in read_limited.headers
    assert client.get("/api/v1/environment/latest", headers=operator).status_code == 200
    environment_read_rate_limiter.reset()
    environment_ingest_rate_limiter.reset()
