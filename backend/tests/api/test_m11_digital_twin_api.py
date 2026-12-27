"""Functional API tests for M11 Real-Time Digital Twin.

All fixtures are created through the real M02/M04/M05/M06/M07 endpoints; the
twin endpoints are then checked against the resulting authoritative records.
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

from sqlalchemy import select

from app.models.device import Device
from app.models.digital_twin import DigitalTwinSnapshot, DigitalTwinState
from app.models.location import RobotLocation
from app.models.robot import Robot
from tests.conftest import PASSWORD, auth_headers, login

BOUNDARY = [
    {"latitude": 13.0800, "longitude": 100.9800},
    {"latitude": 13.0800, "longitude": 100.9820},
    {"latitude": 13.0820, "longitude": 100.9820},
    {"latitude": 13.0820, "longitude": 100.9800},
]

ZONE = [
    {"latitude": 13.0804, "longitude": 100.9804},
    {"latitude": 13.0804, "longitude": 100.9814},
    {"latitude": 13.0814, "longitude": 100.9814},
    {"latitude": 13.0814, "longitude": 100.9804},
]


def _token(client, username):
    response = login(client, username)
    assert response.status_code == 200, response.text
    return auth_headers(response.json()["access_token"])


def _boundary(client, headers, name="Twin Farm", boundary=None):
    response = client.post(
        "/api/v1/farms/boundary",
        headers=headers,
        json={"farm_name": name, "boundary": boundary or BOUNDARY},
    )
    assert response.status_code == 201, response.text
    body = response.json()
    body["farm_id"] = body["farm_boundary_id"]
    return body


def _robot(client, headers, name="Twin Rover"):
    response = client.post(
        "/api/v1/robots", headers=headers, json={"name": name, "current_password": PASSWORD}
    )
    assert response.status_code == 201, response.text
    return response.json()


def _device(client, headers, name="Twin Node", robot_uid=None):
    payload = {"name": name, "current_password": PASSWORD}
    if robot_uid is not None:
        payload["robot_uid"] = robot_uid
    response = client.post("/api/v1/devices", headers=headers, json=payload)
    assert response.status_code == 201, response.text
    return response.json()


def _heartbeat(client, device, message_id="hb-twin-0001"):
    response = client.post(
        f"/api/v1/devices/{device['device_id']}/heartbeat",
        headers={
            "X-Device-Id": device["device_id"],
            "X-Device-Secret": device["device_secret"],
        },
        json={"message_id": message_id},
    )
    assert response.status_code == 200, response.text
    return response.json()


def _gps(client, device, msg_id, *, lat=13.0810, lon=100.9810, ts=None):
    response = client.post(
        f"/api/v1/devices/{device['device_id']}/location",
        headers={
            "X-Device-Id": device["device_id"],
            "X-Device-Secret": device["device_secret"],
        },
        json={
            "schema_version": "1",
            "msg_id": msg_id,
            "ts": (ts or datetime.now(timezone.utc)).isoformat(),
            "latitude": lat,
            "longitude": lon,
            "accuracy_meters": 4.0,
        },
    )
    assert response.status_code == 200, response.text
    return response.json()


def _soil(client, device, msg_id, *, moisture=41.5, ph=6.7):
    response = client.post(
        f"/api/v1/devices/{device['device_id']}/soil-telemetry",
        headers={
            "X-Device-Id": device["device_id"],
            "X-Device-Secret": device["device_secret"],
        },
        json={
            "schema_version": "1",
            "msg_id": msg_id,
            "ts": datetime.now(timezone.utc).isoformat(),
            "source": "measured",
            "soil_moisture_percent": moisture,
            "soil_ph": ph,
        },
    )
    assert response.status_code == 200, response.text
    return response.json()


def _env(client, device, msg_id, *, temperature=29.5, humidity=61.0, rain="rain"):
    response = client.post(
        f"/api/v1/devices/{device['device_id']}/environment-telemetry",
        headers={
            "X-Device-Id": device["device_id"],
            "X-Device-Secret": device["device_secret"],
        },
        json={
            "schema_version": "1",
            "msg_id": msg_id,
            "ts": datetime.now(timezone.utc).isoformat(),
            "source": "measured",
            "temperature_c": temperature,
            "humidity_percent": humidity,
            "rain_status": rain,
        },
    )
    assert response.status_code == 200, response.text
    return response.json()


def _position(client, headers, device, *, lat=13.0808, lon=100.9808, zone_id=None, verify=False):
    payload = {"latitude": lat, "longitude": lon, "verify": verify}
    if zone_id is not None:
        payload["farm_zone_id"] = zone_id
    if verify:
        payload["current_password"] = PASSWORD
    response = client.put(
        f"/api/v1/devices/{device['device_id']}/position", headers=headers, json=payload
    )
    assert response.status_code == 200, response.text
    return response.json()


# ---------------------------------------------------------------------------
# Farm list / metadata
# ---------------------------------------------------------------------------


def test_farm_list_empty_without_boundary(client, seed_users):
    admin = _token(client, "adminuser")
    response = client.get("/api/v1/digital-twin/farms", headers=admin)
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["total"] == 0
    assert body["items"] == []


def test_farm_list_and_metadata_include_real_boundary(client, seed_users):
    admin = _token(client, "adminuser")
    farm = _boundary(client, admin, name="North Field")
    zone = client.post(
        "/api/v1/farms/zones", headers=admin, json={"name": "Zone A", "boundary": ZONE}
    )
    assert zone.status_code == 201, zone.text

    farms = client.get("/api/v1/digital-twin/farms", headers=admin)
    assert farms.status_code == 200
    body = farms.json()
    assert body["total"] == 1
    item = body["items"][0]
    assert item["farm_id"] == farm["farm_id"]
    assert item["farm_name"] == "North Field"
    assert item["zone_count"] == 1
    assert abs(item["area_sqm"] - farm["area_sqm"]) < 1e-6

    meta = client.get(f"/api/v1/digital-twin/farms/{farm['farm_id']}", headers=admin)
    assert meta.status_code == 200, meta.text
    meta_body = meta.json()
    assert meta_body["farm"]["farm_name"] == "North Field"
    assert meta_body["farm"]["area_acres"] == farm["area_acres"]
    assert len(meta_body["farm"]["boundary"]) == 4
    assert meta_body["zones"][0]["name"] == "Zone A"
    assert meta_body["farm"]["centroid"] is not None
    assert meta_body["transport"]["mqtt_integrated"] is False
    assert meta_body["transport"]["production_realtime"] is False


def test_state_rejects_unknown_farm(client, seed_users):
    admin = _token(client, "adminuser")
    response = client.get("/api/v1/digital-twin/farms/99999/state", headers=admin)
    assert response.status_code == 404, response.text


def test_state_rejects_invalid_farm_id(client, seed_users):
    admin = _token(client, "adminuser")
    assert client.get("/api/v1/digital-twin/farms/0/state", headers=admin).status_code == 422
    assert client.get("/api/v1/digital-twin/farms/abc/state", headers=admin).status_code == 422


# ---------------------------------------------------------------------------
# Robot twin
# ---------------------------------------------------------------------------


def test_robot_without_device_or_gps_reports_unknown_and_no_data(client, seed_users):
    admin = _token(client, "adminuser")
    robot = _robot(client, admin)

    response = client.get(f"/api/v1/digital-twin/robots/{robot['robot_uid']}", headers=admin)
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["robot_uid"] == robot["robot_uid"]
    assert body["online"] is False
    assert body["connection_status"] == "unknown"
    assert body["movement_state"] == "unknown"
    assert body["last_communication_at"] is None
    assert body["gps"]["location_available"] is False
    assert body["gps"]["latitude"] is None
    assert body["gps"]["longitude"] is None
    assert body["gps"]["freshness"] == "no_data"
    assert body["sensor_availability"]["soil"] == "no_data"
    assert body["sensor_availability"]["power"] == "not_integrated"


def test_robot_online_with_fresh_gps(client, seed_users):
    admin = _token(client, "adminuser")
    robot = _robot(client, admin)
    device = _device(client, admin, robot_uid=robot["robot_uid"])
    _heartbeat(client, device)
    _gps(client, device, "gps-twin-0001")

    body = client.get(
        f"/api/v1/digital-twin/robots/{robot['robot_uid']}", headers=admin
    ).json()
    assert body["connection_status"] == "online"
    assert body["online"] is True
    assert body["movement_state"] == "idle"
    assert body["gps"]["location_available"] is True
    assert body["gps"]["latitude"] == 13.0810
    assert body["gps"]["longitude"] == 100.9810
    assert body["gps"]["freshness"] == "fresh"
    assert body["gps"]["age_seconds"] is not None
    assert body["last_communication_at"] is not None
    assert body["components"], "robot component list must not be empty"


def test_robot_stale_then_offline_when_heartbeat_ages(client, seed_users, db):
    admin = _token(client, "adminuser")
    robot = _robot(client, admin)
    device = _device(client, admin, robot_uid=robot["robot_uid"])
    _heartbeat(client, device)

    row = db.scalars(select(Device).where(Device.device_id == device["device_id"])).one()
    now = datetime.now(timezone.utc)
    # Stale window = heartbeat timeout (15s) * 4.
    row.last_seen_at = now - timedelta(seconds=40)
    db.commit()
    stale = client.get(
        f"/api/v1/digital-twin/robots/{robot['robot_uid']}", headers=admin
    ).json()
    assert stale["connection_status"] == "stale"
    assert stale["online"] is False
    assert stale["movement_state"] == "stale"

    row.last_seen_at = now - timedelta(minutes=30)
    db.commit()
    offline = client.get(
        f"/api/v1/digital-twin/robots/{robot['robot_uid']}", headers=admin
    ).json()
    assert offline["connection_status"] == "offline"
    assert offline["online"] is False
    assert offline["movement_state"] == "offline"


def test_robot_with_deactivated_device_is_not_online(client, seed_users):
    """M02 releases the robot-device association when a device is deactivated.

    The twin must not keep reporting the old device as online; with no active
    association the connection state is honestly unknown.
    """
    admin = _token(client, "adminuser")
    robot = _robot(client, admin)
    device = _device(client, admin, robot_uid=robot["robot_uid"])
    _heartbeat(client, device)
    disabled = client.patch(
        f"/api/v1/devices/{device['device_id']}/status",
        headers=admin,
        json={"status": "inactive", "current_password": PASSWORD},
    )
    assert disabled.status_code == 200, disabled.text
    body = client.get(
        f"/api/v1/digital-twin/robots/{robot['robot_uid']}", headers=admin
    ).json()
    assert body["online"] is False
    assert body["connection_status"] in ("unknown", "offline")
    assert body["device_id"] is None


def test_robot_fault_state_reported(client, seed_users):
    admin = _token(client, "adminuser")
    robot = _robot(client, admin)
    device = _device(client, admin, robot_uid=robot["robot_uid"])
    _heartbeat(client, device)
    updated = client.patch(
        f"/api/v1/robots/{robot['robot_uid']}/operational-status",
        headers=admin,
        json={"operational_status": "fault", "current_password": PASSWORD},
    )
    assert updated.status_code == 200, updated.text
    body = client.get(
        f"/api/v1/digital-twin/robots/{robot['robot_uid']}", headers=admin
    ).json()
    assert body["connection_status"] == "fault"
    assert body["online"] is False


def test_stale_gps_marked_stale_with_timestamp(client, seed_users, db):
    admin = _token(client, "adminuser")
    robot = _robot(client, admin)
    device = _device(client, admin, robot_uid=robot["robot_uid"])
    _heartbeat(client, device)

    robot_row = db.scalars(select(Robot).where(Robot.robot_uid == robot["robot_uid"])).one()
    device_row = db.scalars(select(Device).where(Device.device_id == device["device_id"])).one()
    old = datetime.now(timezone.utc) - timedelta(minutes=20)
    db.add(
        RobotLocation(
            robot_id=robot_row.id,
            device_id=device_row.id,
            message_id="gps-stale-0001",
            schema_version="1",
            latitude=13.0809,
            longitude=100.9809,
            accuracy_meters=6.0,
            fix_quality="gps",
            device_timestamp=old,
            received_at=old,
        )
    )
    db.commit()

    body = client.get(
        f"/api/v1/digital-twin/robots/{robot['robot_uid']}", headers=admin
    ).json()
    assert body["gps"]["location_available"] is True
    assert body["gps"]["freshness"] == "stale"
    assert body["gps"]["age_seconds"] >= 900
    assert body["gps"]["latitude"] == 13.0809
    assert body["gps"]["device_timestamp"].startswith(old.date().isoformat())


def test_open_movement_command_only_reported_when_online(client, seed_users, db):
    admin = _token(client, "adminuser")
    robot = _robot(client, admin)
    device = _device(client, admin, robot_uid=robot["robot_uid"])
    _heartbeat(client, device)
    cmd = client.post(
        f"/api/v1/devices/{device['device_id']}/movement-commands",
        headers=admin,
        json={"action": "forward", "speed_percent": 30, "duration_seconds": 5},
    )
    assert cmd.status_code in (200, 201), cmd.text
    online = client.get(
        f"/api/v1/digital-twin/robots/{robot['robot_uid']}", headers=admin
    ).json()
    assert online["movement_state"] in ("accepted", "dispatched")
    assert online["direction"] == "forward"
    assert online["speed_percent"] == 30

    # Age the heartbeat: an open command is intent, not confirmed motion, so
    # the twin must fall back to the telemetry state.
    row = db.scalars(select(Device).where(Device.device_id == device["device_id"])).one()
    row.last_seen_at = datetime.now(timezone.utc) - timedelta(minutes=30)
    db.commit()
    aged = client.get(
        f"/api/v1/digital-twin/robots/{robot['robot_uid']}", headers=admin
    ).json()
    assert aged["movement_state"] == "offline"
    assert aged["direction"] is None
    assert aged["speed_percent"] is None


def test_state_sync_persists_state_and_snapshots(client, seed_users, db):
    admin = _token(client, "adminuser")
    farm = _boundary(client, admin)
    robot = _robot(client, admin)
    device = _device(client, admin, robot_uid=robot["robot_uid"])
    _heartbeat(client, device)

    response = client.get(
        f"/api/v1/digital-twin/farms/{farm['farm_id']}/state",
        headers=admin,
    )
    assert response.status_code == 200, response.text

    robot_row = db.scalars(
        select(Robot).where(Robot.robot_uid == robot["robot_uid"])
    ).one()
    twin_state = db.scalars(
        select(DigitalTwinState).where(DigitalTwinState.robot_id == robot_row.id)
    ).one()
    assert twin_state.farm_boundary_id == farm["farm_id"]
    assert twin_state.sync_status in ("synced", "stale", "offline", "no_data")
    assert twin_state.revision >= 1

    snapshots = db.scalars(
        select(DigitalTwinSnapshot).where(
            DigitalTwinSnapshot.robot_id == robot_row.id
        )
    ).all()
    assert snapshots
    assert snapshots[-1].state_json == twin_state.state_json


# ---------------------------------------------------------------------------
# Farm state: sensors, zones, modules, equipment
# ---------------------------------------------------------------------------


def _setup_farm_with_sensor(client, admin):
    farm = _boundary(client, admin)
    zone = client.post(
        "/api/v1/farms/zones", headers=admin, json={"name": "Zone 1", "boundary": ZONE}
    ).json()
    robot = _robot(client, admin)
    device = _device(client, admin, robot_uid=robot["robot_uid"])
    _heartbeat(client, device)
    return farm, zone, robot, device


def test_state_integrates_soil_and_environment_readings(client, seed_users):
    admin = _token(client, "adminuser")
    farm, zone, robot, device = _setup_farm_with_sensor(client, admin)
    _soil(client, device, "soil-twin-0001", moisture=41.5, ph=6.7)
    _env(client, device, "env-twin-0001", temperature=29.5, humidity=61.0, rain="rain")
    _position(client, admin, device, zone_id=zone["zone_id"])

    state = client.get(
        f"/api/v1/digital-twin/farms/{farm['farm_id']}/state", headers=admin
    ).json()
    assert len(state["sensors"]) == 1
    sensor = state["sensors"][0]
    assert sensor["device_id"] == device["device_id"]
    assert sensor["associated_robot_uid"] == robot["robot_uid"]
    assert sensor["farm_zone_id"] == zone["zone_id"]
    assert sensor["position_available"] is True
    assert sensor["latitude"] == 13.0808
    metrics = {r["metric"]: r for r in sensor["readings"]}
    assert set(metrics) == {
        "soil_moisture",
        "soil_ph",
        "temperature_c",
        "humidity_percent",
        "rain_status",
    }
    assert metrics["soil_moisture"]["value"] == 41.5
    assert metrics["soil_moisture"]["source_module"] == "M04"
    assert metrics["temperature_c"]["value"] == 29.5
    assert metrics["temperature_c"]["unit"] == "°C"
    assert metrics["rain_status"]["value"] == "rain"
    assert metrics["temperature_c"]["recorded_at"] is not None
    assert sensor["freshness"] == "fresh"
    assert sensor["last_reading_at"] is not None
    assert state["zones"][0]["sensor_ids"] == [device["device_id"]]


def test_unpositioned_sensor_not_placed_on_map(client, seed_users):
    admin = _token(client, "adminuser")
    farm, _zone, _robot_row, device = _setup_farm_with_sensor(client, admin)
    _soil(client, device, "soil-twin-0002")
    state = client.get(
        f"/api/v1/digital-twin/farms/{farm['farm_id']}/state", headers=admin
    ).json()
    sensor = state["sensors"][0]
    assert sensor["position_available"] is False
    assert sensor["latitude"] is None
    assert sensor["longitude"] is None


def test_missing_readings_are_null_not_zero(client, seed_users):
    admin = _token(client, "adminuser")
    farm, _zone, _robot, _device_row = _setup_farm_with_sensor(client, admin)
    state = client.get(
        f"/api/v1/digital-twin/farms/{farm['farm_id']}/state", headers=admin
    ).json()
    sensor = state["sensors"][0]
    assert sensor["readings"] == []
    assert sensor["freshness"] == "no_data"
    robot = state["robots"][0]
    assert robot["subsystems"]["battery_percent"] is None
    assert robot["subsystems"]["tank_level_percent"] is None
    assert robot["subsystems"]["flow_rate_lpm"] is None
    assert robot["subsystems"]["power_source_status"] == "not_integrated"
    assert robot["subsystems"]["water_source_status"] == "not_integrated"
    assert robot["subsystems"]["fault_source_status"] == "not_integrated"
    for item in state["equipment"]:
        assert item["status"] == "available"


def test_state_module_statuses_and_transport(client, seed_users):
    admin = _token(client, "adminuser")
    farm, _zone, _robot_row, _device_row = _setup_farm_with_sensor(client, admin)
    state = client.get(
        f"/api/v1/digital-twin/farms/{farm['farm_id']}/state", headers=admin
    ).json()
    statuses = {m["module"]: m["status"] for m in state["modules"]}
    assert statuses["M02"] == "available"
    assert statuses["M04"] == "available"
    assert statuses["M05"] == "available"
    assert statuses["M06"] == "available"
    assert statuses["M07"] == "available"
    for module in ("M08", "M09", "M10", "M17"):
        assert statuses[module] == "available"
    assert statuses["M12"] == "not_integrated"
    transport = state["transport"]
    assert transport["mode"] == "interim_sse"
    assert transport["mqtt_integrated"] is False
    assert transport["production_realtime"] is False
    assert "M12" in transport["note"]


def test_multiple_robots_and_devices(client, seed_users):
    admin = _token(client, "adminuser")
    farm = _boundary(client, admin)
    robots = []
    for idx in (1, 2):
        robot = _robot(client, admin, name=f"Rover {idx}")
        device = _device(client, admin, name=f"Node {idx}", robot_uid=robot["robot_uid"])
        _heartbeat(client, device, message_id=f"hb-multi-000{idx}")
        _gps(client, device, f"gps-multi-000{idx}", lat=13.0800 + idx * 0.0005)
        robots.append(robot)
    state = client.get(
        f"/api/v1/digital-twin/farms/{farm['farm_id']}/state", headers=admin
    ).json()
    assert {r["robot_uid"] for r in state["robots"]} == {r["robot_uid"] for r in robots}
    assert len(state["sensors"]) == 2
    assert all(r["gps"]["location_available"] for r in state["robots"])


def test_sensors_pagination_and_filters(client, seed_users):
    admin = _token(client, "adminuser")
    farm = _boundary(client, admin)
    robot = _robot(client, admin)
    soil_only = _device(client, admin, name="Soil Only", robot_uid=robot["robot_uid"])
    env_only = _device(client, admin, name="Env Only", robot_uid=robot["robot_uid"])
    _soil(client, soil_only, "soil-page-0001")
    _env(client, env_only, "env-page-0001")
    _position(client, admin, soil_only, lat=13.0808, lon=100.9808)

    page = client.get(
        f"/api/v1/digital-twin/farms/{farm['farm_id']}/sensors?limit=1&offset=0",
        headers=admin,
    ).json()
    assert page["total"] == 2
    assert len(page["items"]) == 1

    page2 = client.get(
        f"/api/v1/digital-twin/farms/{farm['farm_id']}/sensors?limit=1&offset=1",
        headers=admin,
    ).json()
    assert len(page2["items"]) == 1
    assert page2["items"][0]["device_id"] != page["items"][0]["device_id"]

    soil_filtered = client.get(
        f"/api/v1/digital-twin/farms/{farm['farm_id']}/sensors?sensor_type=soil",
        headers=admin,
    ).json()
    assert soil_filtered["total"] == 1
    assert soil_filtered["items"][0]["device_id"] == soil_only["device_id"]

    positioned = client.get(
        f"/api/v1/digital-twin/farms/{farm['farm_id']}/sensors?positioned_only=true",
        headers=admin,
    ).json()
    assert positioned["total"] == 1
    assert positioned["items"][0]["device_id"] == soil_only["device_id"]


def test_sensors_invalid_type_rejected(client, seed_users):
    admin = _token(client, "adminuser")
    farm = _boundary(client, admin)
    response = client.get(
        f"/api/v1/digital-twin/farms/{farm['farm_id']}/sensors?sensor_type=water",
        headers=admin,
    )
    assert response.status_code == 422, response.text


# ---------------------------------------------------------------------------
# History
# ---------------------------------------------------------------------------


def test_history_pagination_and_robot_filter(client, seed_users):
    admin = _token(client, "adminuser")
    farm = _boundary(client, admin)
    robot = _robot(client, admin)
    device = _device(client, admin, robot_uid=robot["robot_uid"])
    _heartbeat(client, device)
    for idx in range(3):
        _gps(client, device, f"gps-hist-000{idx}", lat=13.0800 + idx * 0.0002)

    page = client.get(
        f"/api/v1/digital-twin/farms/{farm['farm_id']}/history?limit=2&offset=0",
        headers=admin,
    ).json()
    assert page["total"] == 3
    assert len(page["items"]) == 2
    assert page["items"][0]["robot_uid"] == robot["robot_uid"]
    assert page["items"][0]["device_id"] == device["device_id"]
    assert page["items"][0]["device_timestamp"] is not None

    filtered = client.get(
        f"/api/v1/digital-twin/farms/{farm['farm_id']}/history?robot_uid={robot['robot_uid']}",
        headers=admin,
    ).json()
    assert filtered["total"] == 3
    assert {item["robot_uid"] for item in filtered["items"]} == {robot["robot_uid"]}


def test_history_rejects_inverted_range_and_unknown_robot(client, seed_users):
    admin = _token(client, "adminuser")
    farm = _boundary(client, admin)
    start = datetime.now(timezone.utc)
    end = start - timedelta(minutes=5)
    inverted = client.get(
        f"/api/v1/digital-twin/farms/{farm['farm_id']}/history"
        f"?since={start.isoformat()}&until={end.isoformat()}",
        headers=admin,
    )
    assert inverted.status_code == 422, inverted.text
    unknown = client.get(
        f"/api/v1/digital-twin/farms/{farm['farm_id']}/history?robot_uid=rb-missing",
        headers=admin,
    )
    assert unknown.status_code == 404, unknown.text


def test_history_empty_without_gps(client, seed_users):
    admin = _token(client, "adminuser")
    farm = _boundary(client, admin)
    body = client.get(
        f"/api/v1/digital-twin/farms/{farm['farm_id']}/history", headers=admin
    ).json()
    assert body["total"] == 0
    assert body["items"] == []


def test_robot_endpoint_unknown_uid(client, seed_users):
    admin = _token(client, "adminuser")
    assert (
        client.get("/api/v1/digital-twin/robots/rb-missing", headers=admin).status_code
        == 404
    )
    assert (
        client.get("/api/v1/digital-twin/robots/" + "x" * 40, headers=admin).status_code
        == 422
    )


def test_digital_twin_read_rate_limit(client, seed_users, monkeypatch):
    from app.core import config as config_mod
    from app.core.rate_limit import digital_twin_read_rate_limiter

    admin = _token(client, "adminuser")
    digital_twin_read_rate_limiter.reset()
    settings = config_mod.get_settings()
    monkeypatch.setattr(settings, "digital_twin_rate_limit_per_minute", 2)
    assert client.get("/api/v1/digital-twin/farms", headers=admin).status_code == 200
    assert client.get("/api/v1/digital-twin/farms", headers=admin).status_code == 200
    limited = client.get("/api/v1/digital-twin/farms", headers=admin)
    assert limited.status_code == 429
    assert "Retry-After" in limited.headers
    digital_twin_read_rate_limiter.reset()
