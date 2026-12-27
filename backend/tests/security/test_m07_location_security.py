"""Security tests for M07 GPS tracking and farm mapping."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

from sqlalchemy import select

from app.core.location_events import latest_seq, publish_location_event, recent_events_since, reset_events
from app.core.rate_limit import location_ingest_rate_limiter, location_read_rate_limiter
from app.models.audit import AuthAuditEvent
from tests.conftest import PASSWORD, auth_headers, login

BOUNDARY = [
    {"latitude": 13.0800, "longitude": 100.9800},
    {"latitude": 13.0800, "longitude": 100.9820},
    {"latitude": 13.0820, "longitude": 100.9820},
    {"latitude": 13.0820, "longitude": 100.9800},
]

INNER_ZONE = [
    {"latitude": 13.0804, "longitude": 100.9804},
    {"latitude": 13.0804, "longitude": 100.9814},
    {"latitude": 13.0814, "longitude": 100.9814},
    {"latitude": 13.0814, "longitude": 100.9804},
]


def _token(client, username: str) -> dict[str, str]:
    r = login(client, username)
    assert r.status_code == 200, r.text
    return auth_headers(r.json()["access_token"])


def _setup_robot_device(client, admin: dict[str, str], name: str = "M07"):
    rr = client.post("/api/v1/robots", headers=admin, json={"name": f"{name} Robot", "current_password": PASSWORD})
    assert rr.status_code == 201, rr.text
    robot_uid = rr.json()["robot_uid"]
    dr = client.post(
        "/api/v1/devices",
        headers=admin,
        json={"name": f"{name} Device", "robot_uid": robot_uid, "current_password": PASSWORD},
    )
    assert dr.status_code == 201, dr.text
    dev = dr.json()
    return robot_uid, dev["device_id"], dev["device_secret"]


def _gps_payload(msg_id: str = "gps-sec-0001", ts: str | None = None, **extra):
    data = {
        "schema_version": "1",
        "msg_id": msg_id,
        "ts": ts or datetime.now(timezone.utc).isoformat(),
        "latitude": 13.0810,
        "longitude": 100.9810,
        "accuracy_meters": 3.0,
    }
    data.update(extra)
    return data


def test_all_user_endpoints_require_authentication(client, seed_users):
    checks = [
        ("GET", "/api/v1/farms/boundary"),
        ("POST", "/api/v1/farms/boundary"),
        ("PATCH", "/api/v1/farms/boundary"),
        ("DELETE", "/api/v1/farms/boundary"),
        ("GET", "/api/v1/farms/boundary/revisions"),
        ("POST", "/api/v1/farms/boundary/verify"),
        ("GET", "/api/v1/farms/zones"),
        ("POST", "/api/v1/farms/zones"),
        ("PATCH", "/api/v1/farms/zones/1"),
        ("DELETE", "/api/v1/farms/zones/1"),
        ("GET", "/api/v1/robots/rb-missing/location"),
        ("GET", "/api/v1/robots/rb-missing/locations"),
        ("PUT", "/api/v1/devices/dev-missing/position"),
        ("GET", "/api/v1/farms/positions"),
        ("GET", "/api/v1/farms/map"),
        ("GET", "/api/v1/farms/location/stream"),
        ("GET", "/api/v1/dashboard/location-overview"),
    ]
    for method, url in checks:
        r = client.request(method, url)
        assert r.status_code == 401, f"{method} {url} -> {r.status_code}"


def test_verify_boundary_requires_admin_and_password(client, seed_users):
    admin = _token(client, "adminuser")
    operator = _token(client, "operatoruser")
    viewer = _token(client, "vieweruser")
    assert client.post("/api/v1/farms/boundary", headers=admin, json={"farm_name": "Admin Farm", "boundary": BOUNDARY}).status_code == 201

    assert client.post("/api/v1/farms/boundary/verify", headers=operator, json={"current_password": PASSWORD}).status_code == 403
    assert client.post("/api/v1/farms/boundary/verify", headers=viewer, json={"current_password": PASSWORD}).status_code == 403
    assert client.post("/api/v1/farms/boundary/verify", headers=admin, json={"current_password": "WrongPassword!123"}).status_code in (401, 403)
    assert client.post("/api/v1/farms/boundary/verify", headers=admin, json={"current_password": PASSWORD}).status_code == 200


def test_location_mutations_require_settings_permission(client, seed_users):
    operator = _token(client, "operatoruser")
    viewer = _token(client, "vieweruser")

    assert client.post(
        "/api/v1/farms/boundary",
        headers=operator,
        json={"farm_name": "Operator Farm", "boundary": BOUNDARY},
    ).status_code == 201

    for headers in (viewer,):
        assert client.post(
            "/api/v1/farms/boundary",
            headers=headers,
            json={"farm_name": "Forbidden Farm", "boundary": BOUNDARY},
        ).status_code == 403
        assert client.patch(
            "/api/v1/farms/boundary",
            headers=headers,
            json={"farm_name": "Forbidden Update"},
        ).status_code == 403
        assert client.delete(
            "/api/v1/farms/boundary",
            headers=headers,
        ).status_code == 403
        assert client.post(
            "/api/v1/farms/zones",
            headers=headers,
            json={"name": "Forbidden Zone", "boundary": INNER_ZONE},
        ).status_code == 403
        assert client.patch(
            "/api/v1/farms/zones/1",
            headers=headers,
            json={"name": "Forbidden Update"},
        ).status_code == 403
        assert client.delete(
            "/api/v1/farms/zones/1",
            headers=headers,
        ).status_code == 403
        assert client.put(
            "/api/v1/devices/dev-missing/position",
            headers=headers,
            json={"latitude": 13.081, "longitude": 100.981},
        ).status_code == 403


def test_cross_farmer_idor_blocked_for_zones_positions_and_robots(client, seed_users):
    admin = _token(client, "adminuser")
    operator = _token(client, "operatoruser")

    # Admin owns a boundary, a zone, a robot, and a device.
    assert client.post("/api/v1/farms/boundary", headers=admin, json={"farm_name": "Admin Farm", "boundary": BOUNDARY}).status_code == 201
    zr = client.post("/api/v1/farms/zones", headers=admin, json={"name": "Secret Zone", "boundary": INNER_ZONE})
    assert zr.status_code == 201, zr.text
    admin_zone_id = zr.json()["zone_id"]

    robot_uid, device_id, secret = _setup_robot_device(client, admin, name="AdminOnly")
    r_ing = client.post(
        f"/api/v1/devices/{device_id}/location",
        headers={"X-Device-Id": device_id, "X-Device-Secret": secret},
        json=_gps_payload("gps-idor-0001"),
    )
    assert r_ing.status_code == 200, r_ing.text

    # Operator has NO farm boundary and is NOT assigned to admin's robot.
    assert client.patch(f"/api/v1/farms/zones/{admin_zone_id}", headers=operator, json={"name": "Hijacked"}).status_code == 404
    assert client.delete(f"/api/v1/farms/zones/{admin_zone_id}", headers=operator).status_code == 404
    assert client.get(f"/api/v1/robots/{robot_uid}/location", headers=operator).status_code == 404
    assert client.get(f"/api/v1/robots/{robot_uid}/locations", headers=operator).status_code == 404
    assert client.put(
        f"/api/v1/devices/{device_id}/position",
        headers=operator,
        json={"latitude": 13.081, "longitude": 100.981, "farm_zone_id": admin_zone_id},
    ).status_code == 404

    # Assign a separate robot/device to operator, WITHOUT a farm boundary:
    # operator must still NOT be able to attach admin's zone_id.
    op_robot_uid, op_device_id, _op_secret = _setup_robot_device(client, admin, name="OpAssigned")
    assign = client.post(
        f"/api/v1/robots/{op_robot_uid}/users",
        headers=admin,
        json={"user_id": seed_users["operator"]["id"], "current_password": PASSWORD},
    )
    assert assign.status_code in (200, 201), assign.text
    r_cross_zone = client.put(
        f"/api/v1/devices/{op_device_id}/position",
        headers=operator,
        json={"latitude": 13.081, "longitude": 100.981, "farm_zone_id": admin_zone_id},
    )
    assert r_cross_zone.status_code == 404, r_cross_zone.text


def test_cross_farmer_boundary_update_and_delete_blocked(client, seed_users):
    admin = _token(client, "adminuser")
    operator = _token(client, "operatoruser")
    assert client.post(
        "/api/v1/farms/boundary",
        headers=admin,
        json={"farm_name": "Admin Farm", "boundary": BOUNDARY},
    ).status_code == 201
    assert client.post(
        "/api/v1/farms/boundary",
        headers=operator,
        json={"farm_name": "Operator Farm", "boundary": BOUNDARY},
    ).status_code == 201

    # Operator can only change their own boundary, never admin's.
    upd = client.patch(
        "/api/v1/farms/boundary",
        headers=operator,
        json={"farm_name": "Operator Renamed"},
    )
    assert upd.status_code == 200, upd.text
    assert upd.json()["farm_name"] == "Operator Renamed"
    admin_fb = client.get("/api/v1/farms/boundary", headers=admin).json()
    assert admin_fb["farm_name"] == "Admin Farm"

    # Deleting as operator removes only operator's boundary.
    assert client.delete("/api/v1/farms/boundary", headers=operator).status_code == 200
    assert client.get("/api/v1/farms/boundary", headers=operator).status_code == 404
    assert client.get("/api/v1/farms/boundary", headers=admin).status_code == 200


def test_device_auth_replay_skew_and_body_size_limits(client, seed_users, db):
    admin = _token(client, "adminuser")
    _robot_uid, device_id, secret = _setup_robot_device(client, admin, name="AuthSec")

    # Missing headers
    assert client.post(f"/api/v1/devices/{device_id}/location", json=_gps_payload("gps-auth-0001")).status_code == 401
    # Mismatched device header
    assert client.post(
        f"/api/v1/devices/{device_id}/location",
        headers={"X-Device-Id": "other-dev", "X-Device-Secret": secret},
        json=_gps_payload("gps-auth-0002"),
    ).status_code == 401
    # Bad secret
    assert client.post(
        f"/api/v1/devices/{device_id}/location",
        headers={"X-Device-Id": device_id, "X-Device-Secret": "wrong-secret"},
        json=_gps_payload("gps-auth-0003"),
    ).status_code == 401

    # Clock skew rejected
    old_ts = (datetime.now(timezone.utc) - timedelta(hours=2)).isoformat()
    assert client.post(
        f"/api/v1/devices/{device_id}/location",
        headers={"X-Device-Id": device_id, "X-Device-Secret": secret},
        json=_gps_payload("gps-skew-0001", ts=old_ts),
    ).status_code == 422

    # Valid ingest records client IP in audit event
    ok = client.post(
        f"/api/v1/devices/{device_id}/location",
        headers={"X-Device-Id": device_id, "X-Device-Secret": secret},
        json=_gps_payload("gps-ok-0001"),
    )
    assert ok.status_code == 200, ok.text
    ev = db.scalars(
        select(AuthAuditEvent)
        .where(AuthAuditEvent.event_type == "robot_location_ingested")
        .order_by(AuthAuditEvent.id.desc())
    ).first()
    assert ev is not None
    assert ev.ip_address is not None

    # Replay rejected
    rep = client.post(
        f"/api/v1/devices/{device_id}/location",
        headers={"X-Device-Id": device_id, "X-Device-Secret": secret},
        json=_gps_payload("gps-ok-0001"),
    )
    assert rep.status_code == 409, rep.text

    # Oversized body rejected (413)
    huge = _gps_payload("gps-huge-0001")
    huge["pad"] = "x" * 5000
    assert client.post(
        f"/api/v1/devices/{device_id}/location",
        headers={"X-Device-Id": device_id, "X-Device-Secret": secret},
        json=huge,
    ).status_code == 413


def test_unassociated_device_cannot_ingest_location(client, seed_users):
    admin = _token(client, "adminuser")
    dr = client.post("/api/v1/devices", headers=admin, json={"name": "Lonely", "current_password": PASSWORD})
    assert dr.status_code == 201, dr.text
    dev = dr.json()
    r = client.post(
        f"/api/v1/devices/{dev['device_id']}/location",
        headers={"X-Device-Id": dev["device_id"], "X-Device-Secret": dev["device_secret"]},
        json=_gps_payload("gps-unassoc-001"),
    )
    assert r.status_code == 409, r.text


def test_sse_events_isolated_between_users(client, seed_users):
    reset_events()
    admin = _token(client, "adminuser")
    op_uid_1, dev_1, sec_1 = _setup_robot_device(client, admin, name="Op1")
    op_uid_2, dev_2, sec_2 = _setup_robot_device(client, admin, name="Op2")

    # Assign only Op1's robot to operatoruser.
    assign = client.post(
        f"/api/v1/robots/{op_uid_1}/users",
        headers=admin,
        json={"user_id": seed_users["operator"]["id"], "current_password": PASSWORD},
    )
    assert assign.status_code in (200, 201), assign.text

    start = latest_seq()
    assert client.post(
        f"/api/v1/devices/{dev_1}/location",
        headers={"X-Device-Id": dev_1, "X-Device-Secret": sec_1},
        json=_gps_payload("gps-sse-0001"),
    ).status_code == 200
    assert client.post(
        f"/api/v1/devices/{dev_2}/location",
        headers={"X-Device-Id": dev_2, "X-Device-Secret": sec_2},
        json=_gps_payload("gps-sse-0002"),
    ).status_code == 200

    # Admin sees both robots.
    admin_events, _ = recent_events_since(since_seq=start, allowed_robot_ids=None)
    assert {e["robot_uid"] for e in admin_events} == {op_uid_1, op_uid_2}

    # Verify via service helper used by SSE stream that operator only gets Op1.
    from app.database.session import get_db
    from app.main import app
    from app.models.user import User
    from app.services import robot_service

    override = app.dependency_overrides[get_db]
    gen = override()
    db_sess = next(gen)
    try:
        op_user = db_sess.get(User, seed_users["operator"]["id"])
        allowed = robot_service.accessible_robot_ids(db_sess, op_user)
    finally:
        try:
            next(gen)
        except StopIteration:
            pass
    op_events, _ = recent_events_since(since_seq=start, allowed_robot_ids=allowed)
    assert [e["robot_uid"] for e in op_events] == [op_uid_1]


def test_location_read_rate_limit_returns_429(client, seed_users, monkeypatch):
    admin = _token(client, "adminuser")
    location_read_rate_limiter.reset()
    from app.core import config as config_mod

    settings = config_mod.get_settings()
    monkeypatch.setattr(settings, "location_rate_limit_per_minute", 2)
    assert client.get("/api/v1/farms/zones", headers=admin).status_code == 200
    assert client.get("/api/v1/farms/zones", headers=admin).status_code == 200
    limited = client.get("/api/v1/farms/zones", headers=admin)
    assert limited.status_code == 429
    assert "Retry-After" in limited.headers
    location_read_rate_limiter.reset()


def test_location_ingest_rate_limit_returns_429(client, seed_users, monkeypatch):
    admin = _token(client, "adminuser")
    _robot_uid, device_id, secret = _setup_robot_device(client, admin, name="RLIngest")
    location_ingest_rate_limiter.reset()
    from app.core import config as config_mod

    settings = config_mod.get_settings()
    monkeypatch.setattr(settings, "location_ingest_rate_limit_per_minute", 2)
    headers = {"X-Device-Id": device_id, "X-Device-Secret": secret}
    assert client.post(f"/api/v1/devices/{device_id}/location", headers=headers, json=_gps_payload("gps-rl-0001")).status_code == 200
    assert client.post(f"/api/v1/devices/{device_id}/location", headers=headers, json=_gps_payload("gps-rl-0002")).status_code == 200
    limited = client.post(f"/api/v1/devices/{device_id}/location", headers=headers, json=_gps_payload("gps-rl-0003"))
    assert limited.status_code == 429
    location_ingest_rate_limiter.reset()
