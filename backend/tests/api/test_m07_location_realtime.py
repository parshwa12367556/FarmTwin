"""Real-time SSE tests for the interim M07 location stream."""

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
        "/api/v1/robots",
        headers=admin,
        json={"name": f"{name} Robot", "current_password": PASSWORD},
    )
    assert robot.status_code == 201, robot.text
    body = robot.json()
    device = client.post(
        "/api/v1/devices",
        headers=admin,
        json={
            "name": f"{name} Node",
            "robot_uid": body["robot_uid"],
            "current_password": PASSWORD,
        },
    )
    assert device.status_code == 201, device.text
    return body, device.json()


def _heartbeat(client, device, msg_id="hb-m07-rt-01"):
    response = client.post(
        f"/api/v1/devices/{device['device_id']}/heartbeat",
        headers={
            "X-Device-Id": device["device_id"],
            "X-Device-Secret": device["device_secret"],
        },
        json={"message_id": msg_id},
    )
    assert response.status_code == 200, response.text


def _gps(client, device, msg_id="gps-m07-rt-01", lat=13.0810, lon=100.9810):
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


def _events(response):
    event_type = None
    event_id = None
    data_lines: list[str] = []
    for line in response.iter_lines():
        if line.startswith("event:"):
            event_type = line[6:].strip()
        elif line.startswith("id:"):
            event_id = line[3:].strip()
        elif line.startswith("data:"):
            data_lines.append(line[5:].strip())
        elif line == "" and data_lines:
            yield event_type, event_id, json.loads("\n".join(data_lines))
            event_type = None
            event_id = None
            data_lines = []


def test_stream_snapshot_first_with_cursor(client, seed_users):
    reset_events()
    admin = _token(client, "adminuser")
    farm_id = _boundary(client, admin, "M07 RT Farm", BOUNDARY)
    robot, device = _robot_device(client, admin, "M07RT")
    _heartbeat(client, device)
    _gps(client, device)
    expected_cursor = latest_seq()
    assert expected_cursor >= 1

    with client.stream(
        "GET", "/api/v1/farms/location/stream", headers=admin
    ) as response:
        assert response.status_code == 200
        assert response.headers["cache-control"] == "no-store"
        event_type, event_id, data = next(_events(response))

    assert event_type == "snapshot"
    assert int(event_id) == expected_cursor
    assert data["farm_boundary"]["farm_boundary_id"] == farm_id
    assert data["farm_boundary"]["farm_name"] == "M07 RT Farm"
    assert data["latest_robot_location"]["robot_uid"] == robot["robot_uid"]
    assert data["latest_robot_location"]["latitude"] == 13.0810
    assert data["latest_robot_location"]["location_status"] == "online"
    assert data["robots"][0]["location_status"] == "online"


def test_stream_resume_delivers_missed_event(client, seed_users):
    reset_events()
    admin = _token(client, "adminuser")
    _boundary(client, admin, "M07 Resume", BOUNDARY)
    robot, device = _robot_device(client, admin, "Resume")
    _heartbeat(client, device)
    cursor_before = latest_seq()
    _gps(client, device)

    with client.stream(
        "GET",
        "/api/v1/farms/location/stream",
        headers={**admin, "Last-Event-ID": str(cursor_before)},
    ) as response:
        assert response.status_code == 200
        events = _events(response)
        first_type, _, first_data = next(events)
        second_type, second_id, second_data = next(events)

    assert first_type == "snapshot"
    assert first_data["latest_robot_location"]["robot_uid"] == robot["robot_uid"]
    assert second_type == "location.updated"
    assert int(second_id) > cursor_before
    assert second_data["robot_uid"] == robot["robot_uid"]
    assert second_data["type"] == "location.updated"


def test_stream_snapshot_isolated_between_users(client, seed_users):
    reset_events()
    admin = _token(client, "adminuser")
    operator = _token(client, "operatoruser")
    _boundary(client, admin, "Admin M07", BOUNDARY)
    _boundary(client, operator, "Operator M07", BOUNDARY_B)

    _robot_device(client, admin, "AdminM07")
    op_robot, op_device = _robot_device(client, admin, "OpM07")
    _heartbeat(client, op_device, "hb-m07-op")
    _gps(client, op_device, "gps-m07-op", lat=14.4010, lon=101.2010)
    assign = client.post(
        f"/api/v1/robots/{op_robot['robot_uid']}/users",
        headers=admin,
        json={"user_id": seed_users["operator"]["id"], "current_password": PASSWORD},
    )
    assert assign.status_code in (200, 201), assign.text

    with client.stream(
        "GET", "/api/v1/farms/location/stream", headers=admin
    ) as admin_stream, client.stream(
        "GET", "/api/v1/farms/location/stream", headers=operator
    ) as op_stream:
        _, _, admin_snapshot = next(_events(admin_stream))
        _, _, op_snapshot = next(_events(op_stream))

    assert admin_snapshot["farm_boundary"]["farm_name"] == "Admin M07"
    assert op_snapshot["farm_boundary"]["farm_name"] == "Operator M07"
    assert {r["robot_uid"] for r in op_snapshot["robots"]} == {
        op_robot["robot_uid"]
    }
    assert op_snapshot["latest_robot_location"]["robot_uid"] == op_robot["robot_uid"]


def test_owner_scoped_events_do_not_leak_to_other_users(seed_users):
    reset_events()
    start = latest_seq()
    admin_id = seed_users["administrator"]["id"]
    operator_id = seed_users["operator"]["id"]
    publish_location_event(
        {"type": "boundary.updated", "farm_id": 1},
        farm_owner_user_id=admin_id,
    )
    publish_location_event(
        {"type": "location.updated", "robot_uid": "rb-admin"},
        robot_id=999,
    )

    op_events, _ = recent_events_since(
        since_seq=start, allowed_robot_ids=set(), actor_user_id=operator_id
    )
    assert op_events == []

    admin_events, _ = recent_events_since(
        since_seq=start, allowed_robot_ids=None, actor_user_id=admin_id
    )
    assert {e["type"] for e in admin_events} == {"boundary.updated", "location.updated"}
    reset_events()


def test_disconnect_closes_stream_cleanly(client, seed_users):
    reset_events()
    admin = _token(client, "adminuser")
    _boundary(client, admin, "M07 Close", BOUNDARY)
    with client.stream(
        "GET", "/api/v1/farms/location/stream", headers=admin
    ) as response:
        assert response.status_code == 200
        _, _, data = next(_events(response))
        assert data is not None
    with client.stream(
        "GET", "/api/v1/farms/location/stream", headers=admin
    ) as second:
        assert second.status_code == 200
        _, _, data2 = next(_events(second))
        assert data2 is not None


def test_stream_requires_authentication(client, seed_users):
    response = client.get("/api/v1/farms/location/stream")
    assert response.status_code == 401
