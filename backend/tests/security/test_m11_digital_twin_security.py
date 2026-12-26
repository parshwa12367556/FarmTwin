"""Security tests for M11 Real-Time Digital Twin.

Focus: authentication, authorization, farmer isolation (IDOR), event-stream
scoping, malformed event handling and rate limiting.
"""

from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import select

from app.core.location_events import (
    latest_seq,
    publish_location_event,
    recent_events_since,
    reset_events,
)
from app.core.rate_limit import digital_twin_read_rate_limiter
from app.models.device import Device
from app.models.robot import Robot
from tests.conftest import PASSWORD, auth_headers, login

BOUNDARY_A = [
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
    body = response.json()
    body["farm_id"] = body["farm_boundary_id"]
    return body


def _robot_device(client, admin, name):
    robot = client.post(
        "/api/v1/robots", headers=admin, json={"name": f"{name} Robot", "current_password": PASSWORD}
    )
    assert robot.status_code == 201, robot.text
    robot_body = robot.json()
    device = client.post(
        "/api/v1/devices",
        headers=admin,
        json={"name": f"{name} Node", "robot_uid": robot_body["robot_uid"], "current_password": PASSWORD},
    )
    assert device.status_code == 201, device.text
    return robot_body, device.json()


def _heartbeat(client, device, msg_id):
    response = client.post(
        f"/api/v1/devices/{device['device_id']}/heartbeat",
        headers={
            "X-Device-Id": device["device_id"],
            "X-Device-Secret": device["device_secret"],
        },
        json={"message_id": msg_id},
    )
    assert response.status_code == 200, response.text


def _gps(client, device, msg_id, lat=13.0810, lon=100.9810):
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


def _assign(client, admin, robot_uid, user_id):
    response = client.post(
        f"/api/v1/robots/{robot_uid}/users",
        headers=admin,
        json={"user_id": user_id, "current_password": PASSWORD},
    )
    assert response.status_code in (200, 201), response.text


def _robot_internal_id(db_factory, robot_uid: str) -> int:
    with db_factory() as session:
        robot = session.scalars(select(Robot).where(Robot.robot_uid == robot_uid)).one()
        return robot.id


def test_all_twin_endpoints_require_authentication(client, seed_users):
    checks = [
        ("GET", "/api/v1/digital-twin/farms"),
        ("GET", "/api/v1/digital-twin/farms/1"),
        ("GET", "/api/v1/digital-twin/farms/1/state"),
        ("GET", "/api/v1/digital-twin/farms/1/sensors"),
        ("GET", "/api/v1/digital-twin/farms/1/history"),
        ("GET", "/api/v1/digital-twin/farms/1/stream"),
        ("GET", "/api/v1/digital-twin/robots/rb-missing"),
    ]
    for method, url in checks:
        response = client.request(method, url)
        assert response.status_code == 401, f"{method} {url} -> {response.status_code}"


def test_cross_farmer_farm_access_is_404(client, seed_users):
    admin = _token(client, "adminuser")
    operator = _token(client, "operatoruser")
    admin_farm = _boundary(client, admin, "Admin Farm", BOUNDARY_A)
    operator_farm = _boundary(client, operator, "Operator Farm", BOUNDARY_B)

    for url in (
        f"/api/v1/digital-twin/farms/{admin_farm['farm_id']}",
        f"/api/v1/digital-twin/farms/{admin_farm['farm_id']}/state",
        f"/api/v1/digital-twin/farms/{admin_farm['farm_id']}/sensors",
        f"/api/v1/digital-twin/farms/{admin_farm['farm_id']}/history",
        f"/api/v1/digital-twin/farms/{admin_farm['farm_id']}/stream",
    ):
        response = client.get(url, headers=operator)
        assert response.status_code == 404, f"{url} -> {response.status_code}"

    # The operator still sees their own farm.
    own = client.get(
        f"/api/v1/digital-twin/farms/{operator_farm['farm_id']}/state", headers=operator
    )
    assert own.status_code == 200, own.text
    assert own.json()["farm"]["farm_name"] == "Operator Farm"


def test_farm_list_only_returns_own_farm(client, seed_users):
    admin = _token(client, "adminuser")
    operator = _token(client, "operatoruser")
    _boundary(client, admin, "Admin Farm", BOUNDARY_A)
    _boundary(client, operator, "Operator Farm", BOUNDARY_B)

    admin_farms = client.get("/api/v1/digital-twin/farms", headers=admin).json()
    assert {f["farm_name"] for f in admin_farms["items"]} == {"Admin Farm", "Operator Farm"}

    operator_farms = client.get("/api/v1/digital-twin/farms", headers=operator).json()
    assert operator_farms["total"] == 1
    assert operator_farms["items"][0]["farm_name"] == "Operator Farm"


def test_cross_farmer_robot_twin_is_404(client, seed_users):
    admin = _token(client, "adminuser")
    operator = _token(client, "operatoruser")
    admin_robot, admin_device = _robot_device(client, admin, "Admin")
    _heartbeat(client, admin_device, "hb-sec-admin-01")
    _gps(client, admin_device, "gps-sec-admin-01")

    assert (
        client.get(
            f"/api/v1/digital-twin/robots/{admin_robot['robot_uid']}", headers=operator
        ).status_code
        == 404
    )

    op_robot, op_device = _robot_device(client, admin, "Operator")
    _assign(client, admin, op_robot["robot_uid"], seed_users["operator"]["id"])
    _heartbeat(client, op_device, "hb-sec-op-01")
    _gps(client, op_device, "gps-sec-op-01", lat=14.4010, lon=101.2010)

    own = client.get(
        f"/api/v1/digital-twin/robots/{op_robot['robot_uid']}", headers=operator
    )
    assert own.status_code == 200, own.text
    assert own.json()["gps"]["latitude"] == 14.4010


def test_operator_state_hides_unassigned_robots_and_sensors(client, seed_users):
    admin = _token(client, "adminuser")
    operator = _token(client, "operatoruser")
    _boundary(client, admin, "Admin Farm", BOUNDARY_A)
    _boundary(client, operator, "Operator Farm", BOUNDARY_B)

    admin_robot, admin_device = _robot_device(client, admin, "Admin")
    _heartbeat(client, admin_device, "hb-sec-admin-02")
    _gps(client, admin_device, "gps-sec-admin-02")
    pos = client.put(
        f"/api/v1/devices/{admin_device['device_id']}/position",
        headers=admin,
        json={"latitude": 13.0810, "longitude": 100.9810},
    )
    assert pos.status_code == 200, pos.text

    op_robot, op_device = _robot_device(client, admin, "Operator")
    _assign(client, admin, op_robot["robot_uid"], seed_users["operator"]["id"])
    _heartbeat(client, op_device, "hb-sec-op-02")

    state = client.get(
        "/api/v1/digital-twin/farms/"
        + str(client.get("/api/v1/digital-twin/farms", headers=operator).json()["items"][0]["farm_id"])
        + "/state",
        headers=operator,
    )
    assert state.status_code == 200, state.text
    body = state.json()
    assert {r["robot_uid"] for r in body["robots"]} == {op_robot["robot_uid"]}
    assert {s["device_id"] for s in body["sensors"]} == {op_device["device_id"]}


def test_admin_sensor_from_other_farm_not_merged_into_each_farm(client, seed_users):
    admin = _token(client, "adminuser")
    operator = _token(client, "operatoruser")
    farm_a = _boundary(client, admin, "Farm A", BOUNDARY_A)
    farm_b = _boundary(client, operator, "Farm B", BOUNDARY_B)

    _robot_a, device_a = _robot_device(client, admin, "FarmA")
    _heartbeat(client, device_a, "hb-scope-a-01")
    positioned = client.put(
        f"/api/v1/devices/{device_a['device_id']}/position",
        headers=admin,
        json={"latitude": 13.0810, "longitude": 100.9810},
    )
    assert positioned.status_code == 200, positioned.text

    state_a = client.get(
        f"/api/v1/digital-twin/farms/{farm_a['farm_id']}/state", headers=admin
    ).json()
    assert device_a["device_id"] in {s["device_id"] for s in state_a["sensors"]}

    state_b = client.get(
        f"/api/v1/digital-twin/farms/{farm_b['farm_id']}/state", headers=admin
    ).json()
    assert device_a["device_id"] not in {s["device_id"] for s in state_b["sensors"]}


def test_invalid_identifiers_are_rejected(client, seed_users):
    admin = _token(client, "adminuser")
    for url in (
        "/api/v1/digital-twin/farms/0/state",
        "/api/v1/digital-twin/farms/-5/state",
        "/api/v1/digital-twin/farms/not-a-number/state",
        "/api/v1/digital-twin/farms/1/sensors?limit=0",
        "/api/v1/digital-twin/farms/1/sensors?limit=500",
        "/api/v1/digital-twin/farms/1/history?limit=0",
        "/api/v1/digital-twin/robots/" + "x" * 40,
    ):
        response = client.get(url, headers=admin)
        assert response.status_code == 422, f"{url} -> {response.status_code}"


def test_event_stream_isolated_between_farmers(client, seed_users, db_factory):
    reset_events()
    admin = _token(client, "adminuser")
    _boundary(client, admin, "Farm A", BOUNDARY_A)

    admin_robot, admin_device = _robot_device(client, admin, "EvtAdmin")
    op_robot, op_device = _robot_device(client, admin, "EvtOperator")
    _assign(client, admin, op_robot["robot_uid"], seed_users["operator"]["id"])

    start = latest_seq()
    _heartbeat(client, admin_device, "hb-evt-admin-01")
    _heartbeat(client, op_device, "hb-evt-op-01")
    _gps(client, admin_device, "gps-evt-admin-01")
    _gps(client, op_device, "gps-evt-op-01", lat=14.4010, lon=101.2010)

    # Boundary event is owner-scoped only.
    publish_location_event(
        {"type": "boundary.updated", "farm_id": 1, "revision": 2},
        farm_owner_user_id=seed_users["administrator"]["id"],
    )

    admin_events, _ = recent_events_since(since_seq=start, allowed_robot_ids=None)
    admin_uids = {e.get("robot_uid") for e in admin_events if e.get("robot_uid")}
    assert admin_uids == {admin_robot["robot_uid"], op_robot["robot_uid"]}
    assert any(e.get("type") == "boundary.updated" for e in admin_events)

    # Operator scope: only their assigned robot, and no owner-only events.
    from app.models.user import User
    from app.services import robot_service

    with db_factory() as session:
        op_user = session.get(User, seed_users["operator"]["id"])
        allowed = robot_service.accessible_robot_ids(session, op_user)
    assert allowed == {_robot_internal_id(db_factory, op_robot["robot_uid"])}

    op_events, _ = recent_events_since(
        since_seq=start,
        allowed_robot_ids=allowed,
        actor_user_id=seed_users["operator"]["id"],
    )
    op_uids = {e.get("robot_uid") for e in op_events if e.get("robot_uid")}
    assert op_uids == {op_robot["robot_uid"]}
    assert all(e.get("type") != "boundary.updated" for e in op_events)
    for event in op_events:
        assert "_robot_id" not in event
        assert "_farm_owner_user_id" not in event


def test_stream_snapshot_scoped_to_authorized_farmer(client, seed_users):
    reset_events()
    admin = _token(client, "adminuser")
    operator = _token(client, "operatoruser")
    _boundary(client, admin, "Admin Farm", BOUNDARY_A)
    op_farm = _boundary(client, operator, "Operator Farm", BOUNDARY_B)

    admin_robot, admin_device = _robot_device(client, admin, "SnapAdmin")
    _heartbeat(client, admin_device, "hb-snap-admin-01")
    _gps(client, admin_device, "gps-snap-admin-01")

    op_robot, op_device = _robot_device(client, admin, "SnapOperator")
    _assign(client, admin, op_robot["robot_uid"], seed_users["operator"]["id"])
    _heartbeat(client, op_device, "hb-snap-op-01")
    _gps(client, op_device, "gps-snap-op-01", lat=14.4010, lon=101.2010)

    with client.stream(
        "GET", f"/api/v1/digital-twin/farms/{op_farm['farm_id']}/stream", headers=operator
    ) as response:
        assert response.status_code == 200
        assert response.headers["content-type"].startswith("text/event-stream")
        snapshot = None
        for line in response.iter_lines():
            if line.startswith("data:"):
                import json

                snapshot = json.loads(line[5:].strip())
                break
    assert snapshot is not None
    assert snapshot["farm"]["farm_name"] == "Operator Farm"
    assert {r["robot_uid"] for r in snapshot["robots"]} == {op_robot["robot_uid"]}
    assert admin_robot["robot_uid"] not in {r["robot_uid"] for r in snapshot["robots"]}
    assert snapshot["transport"]["mqtt_integrated"] is False


def test_malformed_events_do_not_break_filtering():
    reset_events()
    publish_location_event({"type": "location.updated"}, robot_id=None)
    publish_location_event({}, robot_id=12345)
    publish_location_event({"type": "weird", "extra": {"nested": [1, 2, 3]}}, robot_id=7)
    events, cursor = recent_events_since(since_seq=0, allowed_robot_ids={7})
    assert cursor >= 3
    assert [e.get("type") for e in events] == ["weird"]
    assert "seq" in events[0]


def test_duplicate_and_out_of_order_events_are_skipped():
    reset_events()
    first = publish_location_event({"type": "location.updated"}, robot_id=1)
    second = publish_location_event({"type": "location.updated"}, robot_id=1)
    assert second > first

    events, cursor = recent_events_since(since_seq=first, allowed_robot_ids={1})
    assert [e["seq"] for e in events] == [second]
    assert cursor == second

    # Re-polling with the same cursor must not replay anything.
    replay, _ = recent_events_since(since_seq=cursor, allowed_robot_ids={1})
    assert replay == []

    # An older cursor replays both in publish order (never out of order).
    all_events, _ = recent_events_since(since_seq=0, allowed_robot_ids={1})
    assert [e["seq"] for e in all_events] == sorted(e["seq"] for e in all_events)


def test_twin_rate_limit_header(client, seed_users, monkeypatch):
    from app.core import config as config_mod

    admin = _token(client, "adminuser")
    digital_twin_read_rate_limiter.reset()
    monkeypatch.setattr(
        config_mod.get_settings(), "digital_twin_rate_limit_per_minute", 1
    )
    assert client.get("/api/v1/digital-twin/farms", headers=admin).status_code == 200
    limited = client.get("/api/v1/digital-twin/farms", headers=admin)
    assert limited.status_code == 429
    assert int(limited.headers["Retry-After"]) >= 1
    digital_twin_read_rate_limiter.reset()


def test_unassigned_robots_and_sensors_absent_from_farmer_twin(client, seed_users, db):
    """A farmer with a farm but no assigned robots sees an empty, honest twin."""
    admin = _token(client, "adminuser")
    operator = _token(client, "operatoruser")
    _boundary(client, operator, "Operator Farm", BOUNDARY_B)
    _robot_device(client, admin, "Unrelated")

    device_row = db.scalars(select(Device).where(Device.name == "Unrelated Node")).one()
    assert device_row is not None

    op_farms = client.get("/api/v1/digital-twin/farms", headers=operator).json()
    state = client.get(
        f"/api/v1/digital-twin/farms/{op_farms['items'][0]['farm_id']}/state",
        headers=operator,
    ).json()
    assert state["sensors"] == []
    assert state["robots"] == []
    assert state["farm"]["farm_name"] == "Operator Farm"
    assert state["farm"]["boundary"], "operator's own boundary must still render"
