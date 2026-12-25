from __future__ import annotations

from datetime import datetime, timezone

from app.core.rate_limit import movement_user_rate_limiter
from tests.conftest import PASSWORD, auth_headers, login


def _token(client, username):
    response = login(client, username)
    assert response.status_code == 200, response.text
    return auth_headers(response.json()["access_token"])


def _robot(client, admin, name="M06 Sec Rover"):
    response = client.post(
        "/api/v1/robots", headers=admin, json={"name": name, "current_password": PASSWORD}
    )
    assert response.status_code == 201, response.text
    return response.json()


def _device(client, admin, name="M06 Sec Node", robot_uid=None):
    payload = {"name": name, "current_password": PASSWORD}
    if robot_uid is not None:
        payload["robot_uid"] = robot_uid
    response = client.post("/api/v1/devices", headers=admin, json=payload)
    assert response.status_code == 201, response.text
    return response.json()


def _online(client, device):
    did = device["device_id"]
    secret = device["device_secret"]
    hb = client.post(
        f"/api/v1/devices/{did}/heartbeat",
        headers={"X-Device-Id": did, "X-Device-Secret": secret},
        json={"message_id": "hb-m06-sec-0001"},
    )
    assert hb.status_code == 200, hb.text


def test_movement_requires_auth_and_permission(client, seed_users):
    admin = _token(client, "adminuser")
    robot = _robot(client, admin)
    device = _device(client, admin, robot_uid=robot["robot_uid"])
    did = device["device_id"]
    _online(client, device)

    assert client.post(
        f"/api/v1/devices/{did}/movement-commands",
        json={"action": "forward", "speed_percent": 10, "duration_seconds": 1},
    ).status_code == 401

    viewer = _token(client, "vieweruser")
    denied = client.post(
        f"/api/v1/devices/{did}/movement-commands",
        headers=viewer,
        json={"action": "forward", "speed_percent": 10, "duration_seconds": 1},
    )
    assert denied.status_code == 403
    assert denied.json() == {"error": "forbidden"}


def test_movement_object_scope_blocks_other_users(client, seed_users):
    admin = _token(client, "adminuser")
    viewer = _token(client, "vieweruser")
    robot = _robot(client, admin)
    device = _device(client, admin, robot_uid=robot["robot_uid"])
    did = device["device_id"]
    _online(client, device)

    response = client.get(f"/api/v1/devices/{did}/control-state", headers=viewer)
    assert response.status_code == 404


def test_movement_validation_rejections(client, seed_users):
    admin = _token(client, "adminuser")
    robot = _robot(client, admin)
    device = _device(client, admin, robot_uid=robot["robot_uid"])
    did = device["device_id"]
    _online(client, device)
    headers = admin

    for payload in (
        {"action": "spin", "speed_percent": 10, "duration_seconds": 1},
        {"action": "forward", "speed_percent": 0, "duration_seconds": 1},
        {"action": "forward", "speed_percent": 101, "duration_seconds": 1},
        {"action": "forward", "speed_percent": 10, "duration_seconds": 0},
        {"action": "forward", "speed_percent": 10, "duration_seconds": 301},
        {"action": "forward", "speed_percent": 10, "duration_seconds": 1, "extra": "x"},
    ):
        response = client.post(
            f"/api/v1/devices/{did}/movement-commands",
            headers=headers,
            json=payload,
        )
        assert response.status_code == 422, (payload, response.text)


def test_emergency_stop_priority(client, seed_users):
    admin = _token(client, "adminuser")
    robot = _robot(client, admin)
    device = _device(client, admin, robot_uid=robot["robot_uid"])
    did = device["device_id"]
    _online(client, device)

    stop = client.post(
        f"/api/v1/devices/{did}/emergency-stop",
        headers=admin,
        json={"reason": "test"},
    )
    assert stop.status_code == 200

    denied = client.post(
        f"/api/v1/devices/{did}/movement-commands",
        headers=admin,
        json={"action": "forward", "speed_percent": 10, "duration_seconds": 1},
    )
    assert denied.status_code == 409
    assert denied.json()["error"] == "emergency_stop_active"

    reset = client.post(
        f"/api/v1/devices/{did}/emergency-stop/reset",
        headers=admin,
        json={"current_password": "wrong", "reason": "reset"},
    )
    assert reset.status_code == 403


def test_rate_limit_enforcement(client, seed_users, monkeypatch):
    from app.core.config import get_settings

    admin = _token(client, "adminuser")
    robot = _robot(client, admin)
    device = _device(client, admin, robot_uid=robot["robot_uid"])
    did = device["device_id"]
    _online(client, device)

    settings = get_settings().model_copy(
        update={"movement_user_rate_limit_per_minute": 1}
    )
    monkeypatch.setattr("app.core.rate_limit.get_settings", lambda: settings)
    movement_user_rate_limiter.reset()

    first = client.post(
        f"/api/v1/devices/{did}/movement-commands",
        headers=admin,
        json={"action": "forward", "speed_percent": 10, "duration_seconds": 1},
    )
    assert first.status_code == 201
    second = client.post(
        f"/api/v1/devices/{did}/movement-commands",
        headers=admin,
        json={"action": "forward", "speed_percent": 10, "duration_seconds": 1},
    )
    assert second.status_code == 429
    assert second.json() == {"error": "rate_limited"}
    assert "Retry-After" in second.headers
    movement_user_rate_limiter.reset()
