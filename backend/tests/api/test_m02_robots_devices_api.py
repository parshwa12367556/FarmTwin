"""API tests: M02 robot and device management, associations, heartbeat and credentials."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
import logging

from app.core.device_security import hash_device_secret
from app.database.base import utcnow
from app.models.audit import AuthAuditEvent
from app.models.device import Device, DeviceCredential
from tests.conftest import PASSWORD, auth_headers, login


def _token(client, username):
    response = login(client, username)
    assert response.status_code == 200, response.text
    return auth_headers(response.json()["access_token"])


def _robot(client, headers, **overrides):
    payload = {"name": "Field Rover", "model": "FT-ESP32", "current_password": PASSWORD}
    payload.update(overrides)
    response = client.post("/api/v1/robots", headers=headers, json=payload)
    assert response.status_code == 201, response.text
    return response.json()


def _device(client, headers, **overrides):
    payload = {
        "name": "ESP32 Node",
        "device_type": "rover",
        "firmware_version": "1.0.0",
        "configuration": {"heartbeat_interval_s": 5},
        "current_password": PASSWORD,
    }
    payload.update(overrides)
    response = client.post("/api/v1/devices", headers=headers, json=payload)
    assert response.status_code == 201, response.text
    return response.json()


def _heartbeat(client, device_id, secret, message_id, **overrides):
    payload = {"message_id": message_id}
    payload.update(overrides)
    return client.post(
        f"/api/v1/devices/{device_id}/heartbeat",
        headers={"X-Device-Id": device_id, "X-Device-Secret": secret},
        json=payload,
    )


def test_robot_registration_update_status_and_audit(client, seed_users, db_factory):
    admin = _token(client, "adminuser")
    operator = _token(client, "operatoruser")
    viewer = _token(client, "vieweruser")

    assert client.get("/api/v1/robots").status_code == 401
    assert client.post("/api/v1/robots", headers=operator, json={"name": "X", "current_password": PASSWORD}).status_code == 403
    assert client.post("/api/v1/robots", headers=viewer, json={"name": "X", "current_password": PASSWORD}).status_code == 403

    missing_password = client.post("/api/v1/robots", headers=admin, json={"name": "No Reauth"})
    assert missing_password.status_code == 422
    wrong_password = client.post(
        "/api/v1/robots",
        headers=admin,
        json={"name": "Wrong Reauth", "current_password": "WrongPass!2026"},
    )
    assert wrong_password.status_code == 403
    assert wrong_password.json()["error"] == "reauthentication_failed"

    robot = _robot(client, admin)
    assert robot["robot_uid"].startswith("rb-")
    assert robot["status"] == "active"
    assert robot["operational_status"] == "idle"
    assert "id" not in robot

    listing = client.get("/api/v1/robots", headers=admin)
    assert listing.status_code == 200
    assert listing.json()["total"] == 1
    assert listing.json()["items"][0]["robot_uid"] == robot["robot_uid"]

    fetched = client.get(f"/api/v1/robots/{robot['robot_uid']}", headers=admin)
    assert fetched.status_code == 200
    assert fetched.json()["name"] == "Field Rover"

    updated = client.patch(
        f"/api/v1/robots/{robot['robot_uid']}",
        headers=admin,
        json={"name": "Renamed Rover", "description": "North field", "current_password": PASSWORD},
    )
    assert updated.status_code == 200
    assert updated.json()["name"] == "Renamed Rover"

    operating = client.patch(
        f"/api/v1/robots/{robot['robot_uid']}/operational-status",
        headers=admin,
        json={"operational_status": "operating", "current_password": PASSWORD},
    )
    assert operating.status_code == 200
    assert operating.json()["operational_status"] == "operating"

    inactive = client.patch(
        f"/api/v1/robots/{robot['robot_uid']}/status",
        headers=admin,
        json={"status": "inactive", "current_password": PASSWORD},
    )
    assert inactive.status_code == 200
    assert inactive.json()["status"] == "inactive"

    # An unassigned operator/viewer cannot see another user's robot (object check).
    assert client.get("/api/v1/robots", headers=operator).json()["total"] == 0
    assert client.get(f"/api/v1/robots/{robot['robot_uid']}", headers=operator).status_code == 404
    assert client.get(f"/api/v1/robots/{robot['robot_uid']}", headers=viewer).status_code == 404

    with db_factory() as session:
        events = {row.event_type for row in session.query(AuthAuditEvent).all()}
        assert {
            "robot_registered",
            "robot_updated",
            "robot_operational_status_changed",
            "robot_status_changed",
        } <= events


def test_robot_user_assignment_controls_object_access(client, seed_users):
    admin = _token(client, "adminuser")
    operator = _token(client, "operatoruser")
    viewer = _token(client, "vieweruser")
    robot = _robot(client, admin)
    robot_uid = robot["robot_uid"]
    device = _device(client, admin, name="Assigned Node", robot_uid=robot_uid)

    # Operator is not assigned yet.
    assert client.get(f"/api/v1/robots/{robot_uid}", headers=operator).status_code == 404
    assert client.get(f"/api/v1/devices/{device['device_id']}", headers=operator).status_code == 404
    assert client.get("/api/v1/devices", headers=operator).json()["total"] == 0

    assigned = client.post(
        f"/api/v1/robots/{robot_uid}/users",
        headers=admin,
        json={"user_id": seed_users["viewer"]["id"], "current_password": PASSWORD},
    )
    assert assigned.status_code == 201, assigned.text
    assert assigned.json()["user_id"] == seed_users["viewer"]["id"]

    duplicate = client.post(
        f"/api/v1/robots/{robot_uid}/users",
        headers=admin,
        json={"user_id": seed_users["viewer"]["id"], "current_password": PASSWORD},
    )
    assert duplicate.status_code == 409

    users = client.get(f"/api/v1/robots/{robot_uid}/users", headers=admin)
    assert users.status_code == 200
    assert users.json()["total"] == 1
    assert client.get(f"/api/v1/robots/{robot_uid}/users", headers=viewer).status_code == 403

    viewer_robot = client.get(f"/api/v1/robots/{robot_uid}", headers=viewer)
    assert viewer_robot.status_code == 200
    viewer_devices = client.get("/api/v1/devices", headers=viewer)
    assert viewer_devices.status_code == 200
    assert viewer_devices.json()["total"] == 1
    assert client.get(f"/api/v1/devices/{device['device_id']}", headers=viewer).status_code == 200
    assert client.get(f"/api/v1/devices/{device['device_id']}/status", headers=viewer).status_code == 200
    assert client.get(f"/api/v1/devices/{device['device_id']}/associations", headers=viewer).status_code == 200
    assert client.get(f"/api/v1/devices/{device['device_id']}/heartbeats", headers=viewer).status_code == 200
    assert client.get(f"/api/v1/robots/{robot_uid}/associations", headers=viewer).status_code == 200
    assert client.post(
        f"/api/v1/robots/{robot_uid}/users",
        headers=viewer,
        json={"user_id": seed_users["viewer"]["id"], "current_password": PASSWORD},
    ).status_code == 403

    removed = client.request(
        "DELETE",
        f"/api/v1/robots/{robot_uid}/users/{seed_users['viewer']['id']}",
        headers=admin,
        json={"current_password": PASSWORD},
    )
    assert removed.status_code == 200
    assert client.get(f"/api/v1/robots/{robot_uid}", headers=viewer).status_code == 404
    assert client.get(f"/api/v1/devices/{device['device_id']}", headers=viewer).status_code == 404
    again = client.request(
        "DELETE",
        f"/api/v1/robots/{robot_uid}/users/{seed_users['viewer']['id']}",
        headers=admin,
        json={"current_password": PASSWORD},
    )
    assert again.status_code == 404


def test_device_registration_secret_once_and_updates(client, seed_users, db_factory, caplog):
    admin = _token(client, "adminuser")
    robot = _robot(client, admin)
    caplog.set_level(logging.INFO)
    device = _device(
        client,
        admin,
        name="Rover ESP32",
        robot_uid=robot["robot_uid"],
        description="Main controller",
    )
    secret = device["device_secret"]
    assert device["device_id"].startswith("dev-")
    assert len(secret) >= 32
    assert device["status"] == "active"
    assert device["online"] is False
    assert device["connectivity_status"] == "offline"
    assert device["last_seen_at"] is None
    assert device["robot_uid"] == robot["robot_uid"]
    assert device["has_active_credential"] is True
    assert device["configuration"] == {"heartbeat_interval_s": 5}
    assert device["firmware_version"] == "1.0.0"

    # Plaintext secret is never stored; only its SHA-256 hash is stored.
    with db_factory() as session:
        stored_device = session.query(Device).filter_by(device_id=device["device_id"]).one()
        credential = session.query(DeviceCredential).filter_by(device_id=stored_device.id).one()
        assert secret not in credential.secret_hash
        assert credential.secret_hash == hash_device_secret(secret)
        assert len(credential.secret_hash) == 64

    detail = client.get(f"/api/v1/devices/{device['device_id']}", headers=admin)
    assert detail.status_code == 200
    assert "device_secret" not in detail.json()
    assert secret not in detail.text
    listing = client.get("/api/v1/devices", headers=admin)
    assert secret not in listing.text
    credentials = client.get(f"/api/v1/devices/{device['device_id']}/credentials", headers=admin)
    assert credentials.status_code == 200
    assert credentials.json()["total"] == 1
    assert credentials.json()["items"][0]["status"] == "active"
    assert "secret_hash" not in credentials.text and secret not in credentials.text

    updated = client.patch(
        f"/api/v1/devices/{device['device_id']}",
        headers=admin,
        json={
            "name": "Rover ESP32 v2",
            "firmware_version": "1.2.3",
            "configuration": {"heartbeat_interval_s": 10, "telemetry_interval_s": 2},
            "current_password": PASSWORD,
        },
    )
    assert updated.status_code == 200, updated.text
    assert updated.json()["name"] == "Rover ESP32 v2"
    assert updated.json()["firmware_version"] == "1.2.3"
    assert updated.json()["configuration"] == {"heartbeat_interval_s": 10, "telemetry_interval_s": 2}

    secret_config = client.patch(
        f"/api/v1/devices/{device['device_id']}",
        headers=admin,
        json={"configuration": {"broker_password": "nope"}, "current_password": PASSWORD},
    )
    assert secret_config.status_code == 422
    large_config = client.patch(
        f"/api/v1/devices/{device['device_id']}",
        headers=admin,
        json={"configuration": {"blob": "x" * 5000}, "current_password": PASSWORD},
    )
    assert large_config.status_code == 422
    secret_after_update = client.get(f"/api/v1/devices/{device['device_id']}", headers=admin)
    assert secret not in secret_after_update.text
    assert secret not in caplog.text


def test_device_status_credentials_rotation_and_revocation(client, seed_users, db_factory, caplog):
    admin = _token(client, "adminuser")
    robot = _robot(client, admin)
    device = _device(client, admin, robot_uid=robot["robot_uid"])
    device_id = device["device_id"]
    secret = device["device_secret"]
    caplog.set_level(logging.INFO)
    assert "device_secret" not in client.get(f"/api/v1/devices/{device_id}", headers=admin).text

    disabled = client.patch(
        f"/api/v1/devices/{device_id}/status",
        headers=admin,
        json={"status": "inactive", "current_password": PASSWORD},
    )
    assert disabled.status_code == 200
    assert disabled.json()["status"] == "inactive"
    assert disabled.json()["robot_uid"] is None
    assert disabled.json()["has_active_credential"] is False
    assoc_history = client.get(f"/api/v1/devices/{device_id}/associations", headers=admin)
    assert assoc_history.status_code == 200
    assert assoc_history.json()["items"][0]["status"] == "released"
    assert assoc_history.json()["items"][0]["release_reason"] == "device_inactive"

    rejected = _heartbeat(client, device_id, secret, "msg-disabled-0001")
    assert rejected.status_code == 401
    rotate_inactive = client.post(
        f"/api/v1/devices/{device_id}/credentials/rotate",
        headers=admin,
        json={"current_password": PASSWORD},
    )
    assert rotate_inactive.status_code == 409

    active = client.patch(
        f"/api/v1/devices/{device_id}/status",
        headers=admin,
        json={"status": "active", "current_password": PASSWORD},
    )
    assert active.status_code == 200
    assert active.json()["status"] == "active"
    # Reactivation does not restore a revoked secret.
    assert _heartbeat(client, device_id, secret, "msg-reactivated-0001").status_code == 401

    rotated = client.post(
        f"/api/v1/devices/{device_id}/credentials/rotate",
        headers=admin,
        json={"current_password": PASSWORD},
    )
    assert rotated.status_code == 200, rotated.text
    new_secret = rotated.json()["device_secret"]
    assert new_secret != secret
    assert "device_secret" not in client.get(f"/api/v1/devices/{device_id}", headers=admin).text
    assert _heartbeat(client, device_id, secret, "msg-old-secret-0001").status_code == 401
    assert _heartbeat(client, device_id, new_secret, "msg-new-secret-0001").status_code == 200

    creds = client.get(f"/api/v1/devices/{device_id}/credentials", headers=admin)
    assert creds.status_code == 200
    assert creds.json()["total"] == 2
    statuses = [item["status"] for item in creds.json()["items"]]
    assert statuses.count("active") == 1 and statuses.count("revoked") == 1
    assert new_secret not in creds.text and secret not in creds.text

    revoked = client.post(
        f"/api/v1/devices/{device_id}/credentials/revoke",
        headers=admin,
        json={"current_password": PASSWORD, "reason": "lost_device"},
    )
    assert revoked.status_code == 200
    assert _heartbeat(client, device_id, new_secret, "msg-revoked-0001").status_code == 401
    idempotent = client.post(
        f"/api/v1/devices/{device_id}/credentials/revoke",
        headers=admin,
        json={"current_password": PASSWORD},
    )
    assert idempotent.status_code == 200
    assert new_secret not in caplog.text and secret not in caplog.text

    with db_factory() as session:
        events = session.query(AuthAuditEvent).all()
        blob = " ".join(
            f"{row.event_type} {row.metadata_json or ''} {row.username or ''}"
            for row in events
        )
        assert new_secret not in blob and secret not in blob


def test_association_secure_replacement_and_history(client, seed_users):
    admin = _token(client, "adminuser")
    operator = _token(client, "operatoruser")
    robot_a = _robot(client, admin, name="Robot A")
    robot_b = _robot(client, admin, name="Robot B")
    d1 = _device(client, admin, name="Device 1")
    d2 = _device(client, admin, name="Device 2")
    d3 = _device(client, admin, name="Device 3")
    d4 = _device(client, admin, name="Device 4")

    assert client.post(
        f"/api/v1/devices/{d1['device_id']}/associate",
        headers=operator,
        json={"robot_uid": robot_a["robot_uid"], "current_password": PASSWORD},
    ).status_code == 403

    assoc1 = client.post(
        f"/api/v1/devices/{d1['device_id']}/associate",
        headers=admin,
        json={"robot_uid": robot_a["robot_uid"], "current_password": PASSWORD},
    )
    assert assoc1.status_code == 201, assoc1.text
    assert assoc1.json()["status"] == "active"
    assert client.post(
        f"/api/v1/devices/{d1['device_id']}/associate",
        headers=admin,
        json={"robot_uid": robot_b["robot_uid"], "current_password": PASSWORD},
    ).status_code == 409

    assoc2 = client.post(
        f"/api/v1/devices/{d2['device_id']}/associate",
        headers=admin,
        json={"robot_uid": robot_b["robot_uid"], "current_password": PASSWORD},
    )
    assert assoc2.status_code == 201

    repl = client.post(
        f"/api/v1/devices/{d2['device_id']}/replace",
        headers=admin,
        json={"new_device_id": d3["device_id"], "current_password": PASSWORD},
    )
    assert repl.status_code == 200, repl.text
    assert repl.json()["device_id"] == d3["device_id"]
    assert repl.json()["robot_uid"] == robot_b["robot_uid"]
    assert repl.json()["status"] == "active"

    d2_history = client.get(f"/api/v1/devices/{d2['device_id']}/associations", headers=admin)
    assert d2_history.status_code == 200
    assert d2_history.json()["total"] == 1
    assert d2_history.json()["items"][0]["status"] == "released"
    assert d2_history.json()["items"][0]["release_reason"] == f"replaced_by:{d3['device_id']}"
    d3_current = client.get(f"/api/v1/devices/{d3['device_id']}", headers=admin)
    assert d3_current.json()["robot_uid"] == robot_b["robot_uid"]
    d2_current = client.get(f"/api/v1/devices/{d2['device_id']}", headers=admin)
    assert d2_current.json()["robot_uid"] is None

    duplicate_new = client.post(
        f"/api/v1/devices/{d2['device_id']}/replace",
        headers=admin,
        json={"new_device_id": d3["device_id"], "current_password": PASSWORD},
    )
    assert duplicate_new.status_code == 404
    replace_with_associated = client.post(
        f"/api/v1/devices/{d4['device_id']}/replace",
        headers=admin,
        json={"new_device_id": d3["device_id"], "current_password": PASSWORD},
    )
    assert replace_with_associated.status_code == 404
    same_device = client.post(
        f"/api/v1/devices/{d3['device_id']}/replace",
        headers=admin,
        json={"new_device_id": d3["device_id"], "current_password": PASSWORD},
    )
    assert same_device.status_code == 422

    # Robot deactivation releases active associations safely.
    assoc4 = client.post(
        f"/api/v1/devices/{d4['device_id']}/associate",
        headers=admin,
        json={"robot_uid": robot_b["robot_uid"], "current_password": PASSWORD},
    )
    assert assoc4.status_code == 201
    deactivated = client.patch(
        f"/api/v1/robots/{robot_b['robot_uid']}/status",
        headers=admin,
        json={"status": "inactive", "current_password": PASSWORD},
    )
    assert deactivated.status_code == 200
    assert client.get(f"/api/v1/devices/{d4['device_id']}", headers=admin).json()["robot_uid"] is None
    robot_b_history = client.get(
        f"/api/v1/robots/{robot_b['robot_uid']}/associations", headers=admin
    )
    assert robot_b_history.status_code == 200
    assert robot_b_history.json()["total"] >= 2
    inactive_robot_assoc = client.post(
        f"/api/v1/devices/{d2['device_id']}/associate",
        headers=admin,
        json={"robot_uid": robot_b["robot_uid"], "current_password": PASSWORD},
    )
    assert inactive_robot_assoc.status_code == 409
    assert client.post(
        f"/api/v1/devices/{d2['device_id']}/associate",
        headers=admin,
        json={"robot_uid": "rb-missing000000", "current_password": PASSWORD},
    ).status_code == 404

    # Robot deactivation also released d3; its history keeps the reason.
    d3_history = client.get(f"/api/v1/devices/{d3['device_id']}/associations", headers=admin)
    assert d3_history.status_code == 200
    assert d3_history.json()["items"][0]["release_reason"] == "robot_inactive"
    assert client.request(
        "DELETE",
        f"/api/v1/devices/{d3['device_id']}/association",
        headers=admin,
        json={"current_password": PASSWORD},
    ).status_code == 404

    reassociated = client.post(
        f"/api/v1/devices/{d2['device_id']}/associate",
        headers=admin,
        json={"robot_uid": robot_a["robot_uid"], "current_password": PASSWORD},
    )
    assert reassociated.status_code == 201
    released = client.request(
        "DELETE",
        f"/api/v1/devices/{d2['device_id']}/association",
        headers=admin,
        json={"current_password": PASSWORD, "reason": "maintenance"},
    )
    assert released.status_code == 200
    assert client.get(f"/api/v1/devices/{d2['device_id']}", headers=admin).json()["robot_uid"] is None
    assert client.request(
        "DELETE",
        f"/api/v1/devices/{d2['device_id']}/association",
        headers=admin,
        json={"current_password": PASSWORD},
    ).status_code == 404


def test_heartbeat_auth_online_offline_replay_and_validation(client, seed_users, db_factory):
    admin = _token(client, "adminuser")
    device = _device(client, admin, name="Heartbeat Node")
    device_id = device["device_id"]
    secret = device["device_secret"]

    initial = client.get(f"/api/v1/devices/{device_id}/status", headers=admin)
    assert initial.status_code == 200
    assert initial.json()["online"] is False
    assert initial.json()["connectivity_status"] == "offline"
    assert initial.json()["seconds_since_last_seen"] is None

    assert client.post(f"/api/v1/devices/{device_id}/heartbeat", json={"message_id": "msg-no-auth-0001"}).status_code == 401
    assert _heartbeat(client, device_id, "incorrect-device-value", "msg-wrong-key-0001").status_code == 401
    mismatch = client.post(
        f"/api/v1/devices/{device_id}/heartbeat",
        headers={"X-Device-Id": "dev-otherdevice0000", "X-Device-Secret": secret},
        json={"message_id": "msg-mismatch-0001"},
    )
    assert mismatch.status_code == 401
    assert mismatch.json()["error"] == "invalid_device_credentials"

    now_iso = datetime.now(timezone.utc).isoformat()
    accepted = _heartbeat(
        client,
        device_id,
        secret,
        "msg-valid-0001",
        device_timestamp=now_iso,
        firmware_version="2.0.1",
    )
    assert accepted.status_code == 200, accepted.text
    assert accepted.json()["accepted"] is True
    assert accepted.json()["online"] is True
    assert accepted.json()["firmware_version"] == "2.0.1"
    assert secret not in accepted.text

    detail = client.get(f"/api/v1/devices/{device_id}", headers=admin)
    assert detail.json()["online"] is True
    assert detail.json()["firmware_version"] == "2.0.1"
    assert detail.json()["last_seen_at"] is not None
    assert detail.json()["connectivity_status"] == "online"
    assert client.get("/api/v1/devices?online=true", headers=admin).json()["total"] == 1
    assert client.get("/api/v1/devices?online=false", headers=admin).json()["total"] == 0

    first_seen = detail.json()["last_seen_at"]
    replay = _heartbeat(client, device_id, secret, "msg-valid-0001")
    assert replay.status_code == 409
    assert replay.json()["error"] == "replay_detected"
    history = client.get(f"/api/v1/devices/{device_id}/heartbeats", headers=admin)
    assert history.status_code == 200
    assert history.json()["total"] == 1
    assert history.json()["items"][0]["message_id"] == "msg-valid-0001"
    assert client.get(f"/api/v1/devices/{device_id}", headers=admin).json()["last_seen_at"] == first_seen

    assert _heartbeat(client, device_id, secret, "bad").status_code == 422
    assert client.post(
        f"/api/v1/devices/{device_id}/heartbeat",
        headers={"X-Device-Id": device_id, "X-Device-Secret": secret},
        json={"message_id": "msg-extra-0001", "unexpected": 1},
    ).status_code == 422
    assert client.post(
        f"/api/v1/devices/{device_id}/heartbeat",
        headers={"X-Device-Id": device_id, "X-Device-Secret": secret},
        json={},
    ).status_code == 422
    stale = _heartbeat(
        client,
        device_id,
        secret,
        "msg-stale-0001",
        device_timestamp=(datetime.now(timezone.utc) - timedelta(hours=2)).isoformat(),
    )
    assert stale.status_code == 422

    # Simulate heartbeat timeout by moving last_seen into the past.
    with db_factory() as session:
        stored = session.query(Device).filter_by(device_id=device_id).one()
        stored.last_seen_at = utcnow() - timedelta(seconds=60)
        session.commit()
    offline = client.get(f"/api/v1/devices/{device_id}/status", headers=admin)
    assert offline.json()["online"] is False
    assert offline.json()["connectivity_status"] == "offline"
    assert offline.json()["seconds_since_last_seen"] >= 60
    assert client.get("/api/v1/devices?online=true", headers=admin).json()["total"] == 0
    assert client.get("/api/v1/devices?online=false", headers=admin).json()["total"] == 1

    # Repeated heartbeat with a new message ID comes back online.
    back = _heartbeat(client, device_id, secret, "msg-valid-0002")
    assert back.status_code == 200
    assert client.get(f"/api/v1/devices/{device_id}", headers=admin).json()["online"] is True


def test_heartbeat_rate_limits(client, seed_users, monkeypatch):
    from app.core.config import get_settings
    from app.core.rate_limit import (
        device_auth_rate_limiter,
        device_heartbeat_rate_limiter,
    )

    admin = _token(client, "adminuser")
    device = _device(client, admin)
    device_id = device["device_id"]
    secret = device["device_secret"]
    settings = get_settings().model_copy(
        update={
            "device_auth_rate_limit_per_minute": 2,
            "heartbeat_rate_limit_per_minute": 2,
        }
    )
    monkeypatch.setattr("app.core.rate_limit.get_settings", lambda: settings)
    device_auth_rate_limiter.reset()
    device_heartbeat_rate_limiter.reset()
    assert _heartbeat(client, device_id, "bad-secret", "msg-rate-0001").status_code == 401
    assert _heartbeat(client, device_id, "bad-secret", "msg-rate-0002").status_code == 401
    limited = _heartbeat(client, device_id, secret, "msg-rate-0003")
    assert limited.status_code == 429
    assert limited.json()["error"] == "rate_limited"
    assert "Retry-After" in limited.headers
