"""Security tests for M02: permissions, re-auth, credential handling and audit."""

from __future__ import annotations

from app.models.audit import AuthAuditEvent
from tests.conftest import PASSWORD, auth_headers, login


def _token(client, username):
    response = login(client, username)
    assert response.status_code == 200, response.text
    return auth_headers(response.json()["access_token"])


def _robot(client, admin, name="Security Robot"):
    response = client.post(
        "/api/v1/robots",
        headers=admin,
        json={"name": name, "current_password": PASSWORD},
    )
    assert response.status_code == 201, response.text
    return response.json()


def _device(client, admin, **overrides):
    payload = {"name": "Security Device", "current_password": PASSWORD}
    payload.update(overrides)
    response = client.post("/api/v1/devices", headers=admin, json=payload)
    assert response.status_code == 201, response.text
    return response.json()


def test_m02_routes_require_token_and_admin_permission(client, seed_users):
    admin = _token(client, "adminuser")
    operator = _token(client, "operatoruser")
    viewer = _token(client, "vieweruser")
    robot = _robot(client, admin)
    device = _device(client, admin, robot_uid=robot["robot_uid"])

    protected = [
        ("get", "/api/v1/robots", None),
        ("get", f"/api/v1/robots/{robot['robot_uid']}", None),
        ("get", "/api/v1/devices", None),
        ("get", f"/api/v1/devices/{device['device_id']}", None),
        ("get", f"/api/v1/devices/{device['device_id']}/status", None),
        ("get", f"/api/v1/devices/{device['device_id']}/heartbeats", None),
        ("post", "/api/v1/robots", {"name": "No Token", "current_password": PASSWORD}),
        ("post", "/api/v1/devices", {"name": "No Token", "current_password": PASSWORD}),
    ]
    for method, path, payload in protected:
        kwargs = {"json": payload} if payload is not None else {}
        response = getattr(client, method)(path, **kwargs)
        assert response.status_code == 401, (method, path, response.text)

    writes = [
        ("post", "/api/v1/robots", {"name": "Denied", "current_password": PASSWORD}),
        ("patch", f"/api/v1/robots/{robot['robot_uid']}", {"name": "Denied", "current_password": PASSWORD}),
        ("patch", f"/api/v1/robots/{robot['robot_uid']}/status", {"status": "inactive", "current_password": PASSWORD}),
        ("post", "/api/v1/devices", {"name": "Denied", "current_password": PASSWORD}),
        ("patch", f"/api/v1/devices/{device['device_id']}", {"name": "Denied", "current_password": PASSWORD}),
        ("patch", f"/api/v1/devices/{device['device_id']}/status", {"status": "inactive", "current_password": PASSWORD}),
        ("post", f"/api/v1/devices/{device['device_id']}/associate", {"robot_uid": robot["robot_uid"], "current_password": PASSWORD}),
        ("post", f"/api/v1/devices/{device['device_id']}/credentials/rotate", {"current_password": PASSWORD}),
        ("post", f"/api/v1/devices/{device['device_id']}/credentials/revoke", {"current_password": PASSWORD}),
        ("delete", f"/api/v1/devices/{device['device_id']}/association", {"current_password": PASSWORD}),
    ]
    for headers in (operator, viewer):
        for method, path, payload in writes:
            if method == "delete":
                response = client.request("DELETE", path, headers=headers, json=payload)
            else:
                response = getattr(client, method)(path, headers=headers, json=payload)
            assert response.status_code == 403, (method, path, response.text)
            assert response.json()["error"] == "forbidden"

    # Missing and wrong current_password are rejected before any state change.
    missing = client.post(
        "/api/v1/devices",
        headers=admin,
        json={"name": "No Reauth"},
    )
    assert missing.status_code == 422
    wrong = client.post(
        "/api/v1/devices",
        headers=admin,
        json={"name": "Bad Reauth", "current_password": "WrongPass!2026"},
    )
    assert wrong.status_code == 403
    assert wrong.json()["error"] == "reauthentication_failed"
    wrong_rotate = client.post(
        f"/api/v1/devices/{device['device_id']}/credentials/rotate",
        headers=admin,
        json={"current_password": "WrongPass!2026"},
    )
    assert wrong_rotate.status_code == 403
    assert wrong_rotate.json()["error"] == "reauthentication_failed"


def test_only_administrator_role_can_write_even_if_permission_is_granted(client, seed_users):
    admin = _token(client, "adminuser")
    roles = client.get("/api/v1/roles", headers=admin)
    assert roles.status_code == 200
    operator_role = next(item for item in roles.json()["items"] if item["name"] == "operator")
    current = client.get(
        f"/api/v1/roles/{operator_role['id']}/permissions", headers=admin
    ).json()["permissions"]
    granted = client.put(
        f"/api/v1/roles/{operator_role['id']}/permissions",
        headers=admin,
        json={
            "permissions": sorted(set(current) | {"devices:manage"}),
            "current_password": PASSWORD,
        },
    )
    assert granted.status_code == 200, granted.text
    assert "devices:manage" in granted.json()["permissions"]

    operator = _token(client, "operatoruser")
    create_robot = client.post(
        "/api/v1/robots",
        headers=operator,
        json={"name": "Escalation Attempt", "current_password": PASSWORD},
    )
    assert create_robot.status_code == 403
    assert create_robot.json()["error"] == "forbidden"
    create_device = client.post(
        "/api/v1/devices",
        headers=operator,
        json={"name": "Escalation Attempt", "current_password": PASSWORD},
    )
    assert create_device.status_code == 403


def test_invalid_and_revoked_device_credentials_are_generic_and_audited(
    client, seed_users, db_factory
):
    admin = _token(client, "adminuser")
    device = _device(client, admin)
    device_id = device["device_id"]
    secret = device["device_secret"]

    def heartbeat(dev_id, supplied_secret):
        return client.post(
            f"/api/v1/devices/{device_id}/heartbeat",
            headers={"X-Device-Id": dev_id, "X-Device-Secret": supplied_secret},
            json={"message_id": f"msg-sec-{dev_id[-6:]}-{supplied_secret[:6]}"},
        )

    missing = client.post(
        f"/api/v1/devices/{device_id}/heartbeat",
        json={"message_id": "msg-missing-0001"},
    )
    wrong_id = heartbeat("dev-unknown000000", secret)
    wrong_secret = heartbeat(device_id, "not-the-right-secret")
    revoked = client.post(
        f"/api/v1/devices/{device_id}/credentials/revoke",
        headers=admin,
        json={"current_password": PASSWORD},
    )
    assert revoked.status_code == 200
    after_revoke = heartbeat(device_id, secret)
    for response in (missing, wrong_id, wrong_secret, after_revoke):
        assert response.status_code == 401
        assert response.json() == {"error": "invalid_device_credentials"}
        assert secret not in response.text

    with db_factory() as session:
        events = session.query(AuthAuditEvent).filter_by(event_type="device_auth_failed").all()
        assert len(events) >= 3
        for event in events:
            assert secret not in (event.metadata_json or "")
            assert event.actor_user_id is None
        stored_events = session.query(AuthAuditEvent).all()
        assert all(
            secret not in (event.metadata_json or "")
            for event in stored_events
        )
