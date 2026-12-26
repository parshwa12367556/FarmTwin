"""Real-time transport tests for M11 (interim SSE snapshot + event stream).

The stream is an interim transport over the shared in-process event store
(``app.core.location_events``). Tests verify the snapshot contract, cursor
handling, isolation, reconnect behaviour and subscriber cleanup.
"""

from __future__ import annotations

import json
from datetime import datetime, timezone

from app.core.location_events import (
    latest_seq,
    publish_location_event,
    recent_events_since,
    reset_events,
)
from tests.conftest import PASSWORD, auth_headers, login

BOUNDARY = [
    {"latitude": 13.0800, "longitude": 100.9800},
    {"latitude": 13.0800, "longitude": 100.9820},
    {"latitude": 13.0820, "longitude": 100.9820},
    {"latitude": 13.0820, "longitude": 100.9800},
]

BOUNDARY_B = [
    {"latitude": 14.4000, "longitude": 101.2000},
    {"latitude": 14.4000, "longitude": 101.2020},
    {"latitude": 14.4020, "longitude": 101.2020},
    {"latitude": 14.4020, "longitude": 101.2000},
]


def _token(client, username):
    response = login(client, username)
    assert response.status_code == 200, response.text
    return auth_headers(response.json()["access_token"])


def _boundary(client, headers, name, boundary):
    response = client.post(
        "/api/v1/farms/boundary",
        headers=headers,
        json={"farm_name": name, "boundary": boundary},
    )
    assert response.status_code == 201, response.text
    return response.json()["farm_boundary_id"]


def _robot_device(client, admin, name):
    robot = client.post(
        "/api/v1/robots", headers=admin, json={"name": f"{name} Robot", "current_password": PASSWORD}
    )
    assert robot.status_code == 201, robot.text
    body = robot.json()
    device = client.post(
        "/api/v1/devices",
        headers=admin,
        json={"name": f"{name} Node", "robot_uid": body["robot_uid"], "current_password": PASSWORD},
    )
    assert device.status_code == 201, device.text
    return body, device.json()


def _heartbeat(client, device, msg_id="hb-rt-0001"):
    response = client.post(
        f"/api/v1/devices/{device['device_id']}/heartbeat",
        headers={
            "X-Device-Id": device["device_id"],
            "X-Device-Secret": device["device_secret"],
        },
        json={"message_id": msg_id},
    )
    assert response.status_code == 200, response.text


def _gps(client, device, msg_id="gps-rt-0001", lat=13.0810, lon=100.9810):
    response = client.post(
        f"/api/v1/devices/{device['device_id']}/location",
        headers={
            "X-Device-Id": device["device_id"],
            "X-Device-Secret": device["device_secret"],
        },
        json={
            "schema_version": "1",
            "msg_id": msg_id,
            "ts": datetime.now(timezone.utc).isoformat(),
            "latitude": lat,
            "longitude": lon,
        },
    )
    assert response.status_code == 200, response.text


def _read_snapshot(response):
    event_type = None
    event_id = None
    for line in response.iter_lines():
        if line.startswith("event:"):
            event_type = line[6:].strip()
        elif line.startswith("id:"):
            event_id = line[3:].strip()
        elif line.startswith("data:"):
            return event_type, event_id, json.loads(line[5:].strip())
    return event_type, event_id, None


def test_stream_emits_snapshot_first_with_cursor(client, seed_users):
    reset_events()
    admin = _token(client, "adminuser")
    farm_id = _boundary(client, admin, "RT Farm", BOUNDARY)
    robot, device = _robot_device(client, admin, "RT")
    _heartbeat(client, device)
    _gps(client, device)
    expected_cursor = latest_seq()
    assert expected_cursor >= 1

    with client.stream(
        "GET", f"/api/v1/digital-twin/farms/{farm_id}/stream", headers=admin
    ) as response:
        assert response.status_code == 200
        assert response.headers["cache-control"] == "no-store"
        event_type, event_id, data = _read_snapshot(response)

    assert event_type == "snapshot"
    assert int(event_id) == expected_cursor
    assert data["event_cursor"] == expected_cursor
    assert data["farm"]["farm_name"] == "RT Farm"
    assert data["transport"]["mode"] == "interim_sse"
    assert data["transport"]["production_realtime"] is False
    assert data["robots"][0]["robot_uid"] == robot["robot_uid"]
    assert data["robots"][0]["gps"]["latitude"] == 13.0810


def test_stream_resume_with_last_event_id_header(client, seed_users):
    reset_events()
    admin = _token(client, "adminuser")
    farm_id = _boundary(client, admin, "RT Resume", BOUNDARY)
    _robot_device(client, admin, "Resume")

    with client.stream(
        "GET",
        f"/api/v1/digital-twin/farms/{farm_id}/stream",
        headers={**admin, "Last-Event-ID": "0"},
    ) as response:
        assert response.status_code == 200
        event_type, event_id, data = _read_snapshot(response)
    assert event_type == "snapshot"
    assert data is not None
    assert event_id is not None


def test_backend_restart_resets_cursor_and_snapshot_recovers_state(client, seed_users):
    """After an event-store reset the snapshot is still complete."""
    reset_events()
    admin = _token(client, "adminuser")
    farm_id = _boundary(client, admin, "RT Restart", BOUNDARY)
    robot, device = _robot_device(client, admin, "Restart")
    _heartbeat(client, device)
    _gps(client, device)
    assert latest_seq() > 0

    # Simulate a backend restart: only the in-process event store is lost.
    reset_events()
    assert latest_seq() == 0

    with client.stream(
        "GET",
        f"/api/v1/digital-twin/farms/{farm_id}/stream",
        headers={**admin, "Last-Event-ID": "999999"},
    ) as response:
        assert response.status_code == 200
        _, event_id, data = _read_snapshot(response)
    assert int(event_id) == 0
    assert data["robots"][0]["robot_uid"] == robot["robot_uid"]
    assert data["robots"][0]["gps"]["latitude"] == 13.0810
    assert len(data["farm"]["boundary"]) == 4


def test_concurrent_streams_for_two_users_are_isolated(client, seed_users):
    reset_events()
    admin = _token(client, "adminuser")
    operator = _token(client, "operatoruser")
    admin_farm = _boundary(client, admin, "Admin RT", BOUNDARY)
    op_farm = _boundary(client, operator, "Operator RT", BOUNDARY_B)

    _robot_device(client, admin, "Admin")
    op_robot, op_device = _robot_device(client, admin, "Op")
    _heartbeat(client, op_device, "hb-rt-op-01")
    _gps(client, op_device, "gps-rt-op-01", lat=14.4010, lon=101.2010)
    assign = client.post(
        f"/api/v1/robots/{op_robot['robot_uid']}/users",
        headers=admin,
        json={"user_id": seed_users["operator"]["id"], "current_password": PASSWORD},
    )
    assert assign.status_code in (200, 201), assign.text

    with client.stream(
        "GET", f"/api/v1/digital-twin/farms/{admin_farm}/stream", headers=admin
    ) as admin_stream, client.stream(
        "GET", f"/api/v1/digital-twin/farms/{op_farm}/stream", headers=operator
    ) as op_stream:
        _, _, admin_snapshot = _read_snapshot(admin_stream)
        _, _, op_snapshot = _read_snapshot(op_stream)

    assert admin_snapshot["farm"]["farm_name"] == "Admin RT"
    assert op_snapshot["farm"]["farm_name"] == "Operator RT"
    assert {r["robot_uid"] for r in op_snapshot["robots"]} == {op_robot["robot_uid"]}
    assert all(
        r["robot_uid"] == op_robot["robot_uid"] for r in op_snapshot["robots"]
    )


def test_disconnect_closes_stream_cleanly(client, seed_users):
    reset_events()
    admin = _token(client, "adminuser")
    farm_id = _boundary(client, admin, "RT Close", BOUNDARY)

    with client.stream(
        "GET", f"/api/v1/digital-twin/farms/{farm_id}/stream", headers=admin
    ) as response:
        assert response.status_code == 200
        _, _, data = _read_snapshot(response)
        assert data is not None
    # Context exit closed the generator; a new subscription still works.
    with client.stream(
        "GET", f"/api/v1/digital-twin/farms/{farm_id}/stream", headers=admin
    ) as second:
        _, _, data2 = _read_snapshot(second)
        assert data2 is not None


def test_new_gps_event_reaches_authorized_scope_after_snapshot(client, seed_users):
    reset_events()
    admin = _token(client, "adminuser")
    operator = _token(client, "operatoruser")
    _boundary(client, admin, "Event Farm", BOUNDARY)
    admin_robot, admin_device = _robot_device(client, admin, "Evt")
    op_robot, op_device = _robot_device(client, admin, "EvtOp")
    assign = client.post(
        f"/api/v1/robots/{op_robot['robot_uid']}/users",
        headers=admin,
        json={"user_id": seed_users["operator"]["id"], "current_password": PASSWORD},
    )
    assert assign.status_code in (200, 201), assign.text

    _heartbeat(client, admin_device, "hb-evt-a")
    _heartbeat(client, op_device, "hb-evt-b")
    cursor = latest_seq()

    _gps(client, admin_device, "gps-evt-a", lat=13.0810, lon=100.9810)
    _gps(client, op_device, "gps-evt-b", lat=14.4010, lon=101.2010)

    # Admin scope receives both GPS events.
    admin_events, new_cursor = recent_events_since(since_seq=cursor, allowed_robot_ids=None)
    assert {e["robot_uid"] for e in admin_events} == {
        admin_robot["robot_uid"],
        op_robot["robot_uid"],
    }
    assert all(e["type"] == "location.updated" for e in admin_events)
    assert new_cursor > cursor

    # Operator scope receives only their robot's event; no replay on re-poll.
    from app.database.session import get_db
    from app.main import app
    from app.models.user import User
    from app.services import robot_service

    override = app.dependency_overrides[get_db]
    gen = override()
    session = next(gen)
    try:
        op_user = session.get(User, seed_users["operator"]["id"])
        allowed = robot_service.accessible_robot_ids(session, op_user)
    finally:
        try:
            next(gen)
        except StopIteration:
            pass
    op_events, op_cursor = recent_events_since(since_seq=cursor, allowed_robot_ids=allowed)
    assert [e["robot_uid"] for e in op_events] == [op_robot["robot_uid"]]
    assert op_cursor == new_cursor
    replay, _ = recent_events_since(since_seq=op_cursor, allowed_robot_ids=allowed)
    assert replay == []


def test_unauthorized_stream_is_rejected_before_streaming(client, seed_users):
    admin = _token(client, "adminuser")
    operator = _token(client, "operatoruser")
    admin_farm = _boundary(client, admin, "Private Farm", BOUNDARY)
    response = client.get(
        f"/api/v1/digital-twin/farms/{admin_farm}/stream", headers=operator
    )
    assert response.status_code == 404
    assert response.headers["content-type"].startswith("application/json")


def test_event_payload_never_contains_internal_scope_fields(client, seed_users):
    reset_events()
    admin = _token(client, "adminuser")
    farm_id = _boundary(client, admin, "Internal Farm", BOUNDARY)
    robot, device = _robot_device(client, admin, "Internal")
    _heartbeat(client, device, "hb-int-01")
    _gps(client, device, "gps-int-01")
    events, _ = recent_events_since(since_seq=0, allowed_robot_ids=None)
    assert events, "location ingest must publish an event"
    for event in events:
        assert not any(key.startswith("_") for key in event)
    boundary_events = [e for e in events if e.get("type") == "boundary.updated"]
    assert boundary_events and boundary_events[0]["farm_id"] == farm_id


def test_malformed_event_record_is_skipped_without_crashing(client, seed_users):
    reset_events()
    publish_location_event({"type": "location.updated", "bad": None}, robot_id=1)
    # Inject a raw malformed entry directly into the shared buffer.
    from app.core import location_events

    with location_events._lock:
        location_events._events.append({"not_a_seq": True})
    events, cursor = recent_events_since(since_seq=0, allowed_robot_ids={1})
    assert cursor >= 1
    assert isinstance(events, list)
