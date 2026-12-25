"""Security tests for M04: authentication, authorization, isolation and limits."""

from __future__ import annotations

from datetime import datetime, timezone

from app.core.rate_limit import soil_ingest_rate_limiter, soil_read_rate_limiter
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


def _telemetry(client, device_id, secret, msg_id, *, source="measured", expect=200, moisture=40.0):
    payload = {
        "schema_version": "1",
        "msg_id": msg_id,
        "ts": datetime.now(timezone.utc).isoformat(),
        "source": source,
        "soil_moisture_percent": moisture,
        "soil_ph": 6.8,
    }
    response = client.post(
        f"/api/v1/devices/{device_id}/soil-telemetry",
        headers={"X-Device-Id": device_id, "X-Device-Secret": secret},
        json=payload,
    )
    assert response.status_code == expect, response.text
    return response


def test_soil_read_routes_require_token_and_permission(client, seed_users):
    admin = _token(client, "adminuser")
    viewer = _token(client, "vieweruser")
    robot = _robot(client, admin, "Auth Soil Rover")
    device = _device(client, admin, "Auth Soil Node", robot["robot_uid"])
    _assign(client, admin, robot["robot_uid"], seed_users["viewer"]["id"])

    read_paths = [
        "/api/v1/soil/latest",
        "/api/v1/soil/crop-profiles",
        f"/api/v1/devices/{device['device_id']}/soil/calibration",
        f"/api/v1/devices/{device['device_id']}/soil/thresholds",
        f"/api/v1/devices/{device['device_id']}/soil/readings",
    ]
    for path in read_paths:
        response = client.get(path)
        assert response.status_code == 401, (path, response.text)
        assert response.json() == {"error": "unauthorized"}
        bad = client.get(path, headers={"Authorization": "Bearer not-a-token"})
        assert bad.status_code == 401, (path, bad.text)
    assert client.post("/api/v1/soil/latest").status_code == 405

    # Remove dashboard:view from the viewer role.
    roles = client.get("/api/v1/roles", headers=admin).json()["items"]
    viewer_role = next(item for item in roles if item["name"] == "viewer")
    current = client.get(
        f"/api/v1/roles/{viewer_role['id']}/permissions", headers=admin
    ).json()["permissions"]
    assert "dashboard:view" in current and "history:view" in current
    reduced = [name for name in current if name != "dashboard:view"]
    updated = client.put(
        f"/api/v1/roles/{viewer_role['id']}/permissions",
        headers=admin,
        json={"permissions": reduced, "current_password": PASSWORD},
    )
    assert updated.status_code == 200, updated.text
    for path in (
        "/api/v1/soil/latest",
        "/api/v1/soil/crop-profiles",
        f"/api/v1/devices/{device['device_id']}/soil/calibration",
        f"/api/v1/devices/{device['device_id']}/soil/thresholds",
    ):
        denied = client.get(path, headers=viewer)
        assert denied.status_code == 403, (path, denied.text)
        assert denied.json() == {"error": "forbidden"}
    # History requires history:view, which was not removed yet.
    assert (
        client.get(
            f"/api/v1/devices/{device['device_id']}/soil/readings", headers=viewer
        ).status_code
        == 200
    )
    # Remove history:view too; history reads are now denied.
    reduced_history = [name for name in reduced if name != "history:view"]
    updated = client.put(
        f"/api/v1/roles/{viewer_role['id']}/permissions",
        headers=admin,
        json={"permissions": reduced_history, "current_password": PASSWORD},
    )
    assert updated.status_code == 200, updated.text
    denied_history = client.get(
        f"/api/v1/devices/{device['device_id']}/soil/readings", headers=viewer
    )
    assert denied_history.status_code == 403

    restored = client.put(
        f"/api/v1/roles/{viewer_role['id']}/permissions",
        headers=admin,
        json={"permissions": current, "current_password": PASSWORD},
    )
    assert restored.status_code == 200
    assert client.get("/api/v1/soil/latest", headers=viewer).status_code == 200


def test_soil_write_routes_require_admin_and_reauthentication(
    client, seed_users, db_factory
):
    admin = _token(client, "adminuser")
    operator = _token(client, "operatoruser")
    viewer = _token(client, "vieweruser")
    robot = _robot(client, admin, "Write Soil Rover")
    device = _device(client, admin, "Write Soil Node", robot["robot_uid"])
    device_id = device["device_id"]

    writes = [
        (
            "post",
            f"/api/v1/devices/{device_id}/soil/calibration",
            {
                "moisture_slope": 1.0,
                "moisture_offset": 0.0,
                "ph_slope": 1.0,
                "ph_offset": 0.0,
                "calibrated_at": datetime.now(timezone.utc).isoformat(),
                "current_password": PASSWORD,
            },
        ),
        (
            "put",
            f"/api/v1/devices/{device_id}/soil/thresholds",
            {"moisture_min_percent": 20.0, "current_password": PASSWORD},
        ),
        (
            "put",
            "/api/v1/soil/crop-profiles/CR-SC/thresholds",
            {"moisture_min_percent": 20.0, "current_password": PASSWORD},
        ),
    ]
    for headers in (operator, viewer):
        for method, path, payload in writes:
            response = getattr(client, method)(path, headers=headers, json=payload)
            assert response.status_code == 403, (method, path, response.text)
            assert response.json()["error"] == "forbidden"

    for method, path, payload in writes:
        missing = dict(payload)
        missing.pop("current_password")
        response = getattr(client, method)(path, headers=admin, json=missing)
        assert response.status_code == 422, (method, path, response.text)

        wrong = dict(payload, current_password="WrongPassword!2026")
        response = getattr(client, method)(path, headers=admin, json=wrong)
        assert response.status_code == 403
        assert response.json()["error"] == "reauthentication_failed"

    # Valid admin writes with re-authentication succeed and are audited.
    for method, path, payload in writes:
        response = getattr(client, method)(path, headers=admin, json=payload)
        assert response.status_code == 200, (method, path, response.text)

    from app.models.audit import AuthAuditEvent
    from sqlalchemy import select

    with db_factory() as session:
        event_types = set(
            session.scalars(select(AuthAuditEvent.event_type)).all()
        )
    assert "soil_calibration_configured" in event_types
    assert "soil_device_thresholds_updated" in event_types
    assert "soil_crop_profile_updated" in event_types


def test_soil_ingest_requires_device_credentials_and_hides_secrets(
    client, seed_users
):
    admin = _token(client, "adminuser")
    device = _device(client, admin, "Device Auth Soil Node")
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
            f"/api/v1/devices/{device_id}/soil-telemetry",
            headers=headers,
            json={
                "schema_version": "1",
                "msg_id": "msg-sec-0001",
                "ts": datetime.now(timezone.utc).isoformat(),
                "source": "measured",
                "soil_moisture_percent": 40.0,
            },
        )
        assert response.status_code == 401, (headers, response.text)
        assert response.json() == {"error": "invalid_device_credentials"}
        assert secret not in response.text
        assert "traceback" not in response.text.lower()

    ok = _telemetry(client, device_id, secret, "msg-sec-0002")
    assert secret not in ok.text

    # A user bearer token cannot write telemetry: only device credentials can.
    response = client.post(
        f"/api/v1/devices/{device_id}/soil-telemetry",
        headers=admin,
        json={
            "schema_version": "1",
            "msg_id": "msg-sec-0003",
            "ts": datetime.now(timezone.utc).isoformat(),
            "source": "measured",
            "soil_moisture_percent": 40.0,
        },
    )
    assert response.status_code == 401

    texts = []
    for path in (
        "/api/v1/soil/latest",
        "/api/v1/soil/crop-profiles",
        f"/api/v1/devices/{device_id}/soil/readings",
        f"/api/v1/devices/{device_id}/soil/calibration",
        f"/api/v1/devices/{device_id}/soil/thresholds",
    ):
        response = client.get(path, headers=admin)
        assert response.status_code == 200, (path, response.text)
        texts.append(response.text)
    combined = "\n".join(texts)
    assert secret not in combined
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


def test_soil_object_scope_blocks_other_farmers(client, seed_users):
    admin = _token(client, "adminuser")
    viewer = _token(client, "vieweruser")
    operator = _token(client, "operatoruser")
    robot_a = _robot(client, admin, "Scope Soil A")
    robot_b = _robot(client, admin, "Scope Soil B")
    device_a = _device(client, admin, "Scope Soil Node A", robot_a["robot_uid"])
    device_b = _device(client, admin, "Scope Soil Node B", robot_b["robot_uid"])
    device_c = _device(client, admin, "Scope Soil Loose Node")
    _assign(client, admin, robot_a["robot_uid"], seed_users["viewer"]["id"])
    _assign(client, admin, robot_b["robot_uid"], seed_users["operator"]["id"])
    _telemetry(client, device_a["device_id"], device_a["device_secret"], "msg-scope-0001")
    _telemetry(client, device_b["device_id"], device_b["device_secret"], "msg-scope-0002")
    _telemetry(client, device_c["device_id"], device_c["device_secret"], "msg-scope-0003")

    viewer_latest = client.get("/api/v1/soil/latest", headers=viewer)
    assert viewer_latest.status_code == 200
    assert [item["device_id"] for item in viewer_latest.json()["items"]] == [
        device_a["device_id"]
    ]
    assert device_b["device_id"] not in viewer_latest.text
    assert device_c["device_id"] not in viewer_latest.text

    operator_latest = client.get("/api/v1/soil/latest", headers=operator)
    assert [item["device_id"] for item in operator_latest.json()["items"]] == [
        device_b["device_id"]
    ]

    for path in (
        f"/api/v1/devices/{device_b['device_id']}/soil/readings",
        f"/api/v1/devices/{device_b['device_id']}/soil/calibration",
        f"/api/v1/devices/{device_b['device_id']}/soil/thresholds",
        f"/api/v1/devices/{device_c['device_id']}/soil/readings",
    ):
        denied = client.get(path, headers=viewer)
        assert denied.status_code == 404, (path, denied.text)
        assert device_b["device_id"] not in denied.text

    # Admin sees all three devices; viewer scope also cannot be widened by
    # pagination parameters.
    admin_latest = client.get("/api/v1/soil/latest?limit=100", headers=admin).json()
    assert admin_latest["total"] == 3
    scoped = client.get("/api/v1/soil/latest?limit=100&offset=0", headers=viewer).json()
    assert scoped["total"] == 1


def test_soil_rate_limits_are_per_device_and_per_user(client, seed_users, monkeypatch):
    from app.core.config import get_settings

    admin = _token(client, "adminuser")
    viewer = _token(client, "vieweruser")
    operator = _token(client, "operatoruser")
    device = _device(client, admin, "Rate Soil Node")
    device_id = device["device_id"]
    secret = device["device_secret"]

    settings = get_settings().model_copy(
        update={
            "soil_ingest_rate_limit_per_minute": 1,
            "soil_rate_limit_per_minute": 2,
        }
    )
    monkeypatch.setattr("app.core.rate_limit.get_settings", lambda: settings)
    soil_ingest_rate_limiter.reset()
    soil_read_rate_limiter.reset()

    _telemetry(client, device_id, secret, "msg-rate-0001")
    limited = _telemetry(client, device_id, secret, "msg-rate-0002", expect=429)
    assert limited.json() == {"error": "rate_limited"}
    assert "Retry-After" in limited.headers

    assert client.get("/api/v1/soil/latest", headers=viewer).status_code == 200
    assert client.get("/api/v1/soil/crop-profiles", headers=viewer).status_code == 200
    read_limited = client.get("/api/v1/soil/latest", headers=viewer)
    assert read_limited.status_code == 429
    assert read_limited.json() == {"error": "rate_limited"}
    assert "Retry-After" in read_limited.headers
    # The read limit is per authenticated user, not global.
    assert client.get("/api/v1/soil/latest", headers=operator).status_code == 200
    soil_read_rate_limiter.reset()
    soil_ingest_rate_limiter.reset()
