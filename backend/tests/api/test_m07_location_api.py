"""M07 GPS tracking and farm mapping API tests."""

from __future__ import annotations

from datetime import datetime, timezone

from tests.conftest import PASSWORD, auth_headers, login


def _token(client, username):
    r = login(client, username)
    assert r.status_code == 200, r.text
    return auth_headers(r.json()["access_token"])


def _create_boundary(client, admin, farm_name="Test Farm", boundary=None):
    payload = {"farm_name": farm_name}
    if boundary:
        payload["boundary"] = boundary
    return client.post("/api/v1/farms/boundary", headers=admin, json=payload)


def _create_device(client, admin, robot_uid=None):
    payload = {"name": "M07 Device", "current_password": PASSWORD}
    if robot_uid:
        payload["robot_uid"] = robot_uid
    r = client.post("/api/v1/devices", headers=admin, json=payload)
    return r


def _create_robot(client, admin):
    r = client.post("/api/v1/robots", headers=admin, json={"name": "M07 Robot", "current_password": PASSWORD})
    return r


def test_boundary_create(client, seed_users):
    admin = _token(client, "adminuser")
    pts = [
        {"latitude": 13.0827, "longitude": 100.9848},
        {"latitude": 13.0830, "longitude": 100.9855},
        {"latitude": 13.0835, "longitude": 100.985},
        {"latitude": 13.0830, "longitude": 100.984},
    ]
    r = _create_boundary(client, admin, farm_name="My Farm", boundary=pts)
    assert r.status_code == 201, r.text
    body = r.json()
    assert body["farm_name"] == "My Farm"
    assert body["status"] == "draft"
    assert body["area_sqm"] is not None
    r2 = client.get("/api/v1/farms/boundary", headers=admin)
    assert r2.status_code == 200
    assert r2.json()["farm_name"] == "My Farm"


def test_boundary_invalid_polygon(client, seed_users):
    admin = _token(client, "adminuser")
    # Too few points
    r = _create_boundary(client, admin, farm_name="Bad", boundary=[{"latitude": 0, "longitude": 0}])
    assert r.status_code == 422, r.text
    # Duplicate vertex
    pts = [
        {"latitude": 0, "longitude": 0},
        {"latitude": 0, "longitude": 0},
        {"latitude": 1, "longitude": 1},
        {"latitude": 1, "longitude": 0},
    ]
    r = _create_boundary(client, admin, farm_name="BadVert", boundary=pts)
    assert r.status_code == 422, r.text


def test_unauth_boundary(client, seed_users):
    r = client.get("/api/v1/farms/boundary")
    assert r.status_code == 401, r.text


def test_zone_create_and_list(client, seed_users):
    admin = _token(client, "adminuser")
    pts = [
        {"latitude": 13.0827, "longitude": 100.9848},
        {"latitude": 13.0830, "longitude": 100.9855},
        {"latitude": 13.0835, "longitude": 100.985},
        {"latitude": 13.0830, "longitude": 100.984},
    ]
    _create_boundary(client, admin, farm_name="ZoneFarm", boundary=pts)
    zone_pts = pts
    r = client.post("/api/v1/farms/zones", headers=admin, json={"name": "Zone A", "boundary": zone_pts})
    assert r.status_code == 201, r.text
    assert r.json()["name"] == "Zone A"
    r2 = client.get("/api/v1/farms/zones", headers=admin)
    assert r2.status_code == 200
    assert len(r2.json()) >= 1


def test_zone_outside_farm(client, seed_users):
    admin = _token(client, "adminuser")
    pts = [
        {"latitude": 13.0827, "longitude": 100.9848},
        {"latitude": 13.0830, "longitude": 100.9855},
        {"latitude": 13.0835, "longitude": 100.985},
        {"latitude": 13.0830, "longitude": 100.984},
    ]
    _create_boundary(client, admin, farm_name="ZoneFarm2", boundary=pts)
    # zone far away
    far_pts = [
        {"latitude": 0, "longitude": 0},
        {"latitude": 0.001, "longitude": 0},
        {"latitude": 0.001, "longitude": 0.001},
        {"latitude": 0, "longitude": 0.001},
    ]
    r = client.post("/api/v1/farms/zones", headers=admin, json={"name": "Far Zone", "boundary": far_pts})
    assert r.status_code == 422, r.text


def test_gps_ingestion_and_latest(client, seed_users):
    admin = _token(client, "adminuser")
    robot_r = _create_robot(client, admin)
    assert robot_r.status_code == 201, robot_r.text
    robot_uid = robot_r.json()["robot_uid"]
    dev_r = _create_device(client, admin, robot_uid=robot_uid)
    assert dev_r.status_code == 201, dev_r.text
    dev = dev_r.json()
    did = dev["device_id"]
    secret = dev["device_secret"]
    # heartbeat first
    hb = client.post(f"/api/v1/devices/{did}/heartbeat", headers={"X-Device-Id": did, "X-Device-Secret": secret}, json={"message_id": "hb-00000001"})
    assert hb.status_code == 200, hb.text
    # ingest GPS
    r = client.post(f"/api/v1/devices/{did}/location", headers={"X-Device-Id": did, "X-Device-Secret": secret}, json={
        "schema_version": "1",
        "msg_id": "gps-00000001",
        "ts": datetime.now(timezone.utc).isoformat(),
        "latitude": 13.0827,
        "longitude": 100.9848,
        "accuracy_meters": 5.0,
    })
    assert r.status_code == 200, r.text
    # latest
    r2 = client.get(f"/api/v1/robots/{robot_uid}/location", headers=admin)
    assert r2.status_code == 200, r2.text
    assert r2.json()["latitude"] == 13.0827
    # history
    r3 = client.get(f"/api/v1/robots/{robot_uid}/locations", headers=admin)
    assert r3.status_code == 200
    assert r3.json()["total"] >= 1


def test_gps_replay_rejected(client, seed_users):
    admin = _token(client, "adminuser")
    robot_r = _create_robot(client, admin)
    robot_uid = robot_r.json()["robot_uid"]
    dev_r = _create_device(client, admin, robot_uid=robot_uid)
    dev = dev_r.json()
    did = dev["device_id"]
    secret = dev["device_secret"]
    hb = client.post(f"/api/v1/devices/{did}/heartbeat", headers={"X-Device-Id": did, "X-Device-Secret": secret}, json={"message_id": "hb-00000002"})
    ts = datetime.now(timezone.utc).isoformat()
    r1 = client.post(f"/api/v1/devices/{did}/location", headers={"X-Device-Id": did, "X-Device-Secret": secret}, json={
        "schema_version": "1", "msg_id": "gps-replay-001", "ts": ts, "latitude": 13.0, "longitude": 100.0,
    })
    assert r1.status_code == 200
    r2 = client.post(f"/api/v1/devices/{did}/location", headers={"X-Device-Id": did, "X-Device-Secret": secret}, json={
        "schema_version": "1", "msg_id": "gps-replay-001", "ts": ts, "latitude": 13.0, "longitude": 100.0,
    })
    assert r2.status_code == 409, r2.text


def test_gps_no_data(client, seed_users):
    admin = _token(client, "adminuser")
    robot_r = _create_robot(client, admin)
    robot_uid = robot_r.json()["robot_uid"]
    r = client.get(f"/api/v1/robots/{robot_uid}/location", headers=admin)
    assert r.status_code == 404, r.text


def test_sensor_position_upsert(client, seed_users):
    admin = _token(client, "adminuser")
    dev_r = _create_device(client, admin)
    dev = dev_r.json()
    did = dev["device_id"]
    r = client.put(f"/api/v1/devices/{did}/position", headers=admin, json={
        "latitude": 13.0827, "longitude": 100.9848, "verify": False,
    })
    assert r.status_code == 200, r.text
    assert r.json()["status"] == "draft"
    r2 = client.get("/api/v1/farms/positions", headers=admin)
    assert r2.status_code == 200


def test_farm_map(client, seed_users):
    admin = _token(client, "adminuser")
    pts = [
        {"latitude": 13.0827, "longitude": 100.9848},
        {"latitude": 13.0830, "longitude": 100.9855},
        {"latitude": 13.0835, "longitude": 100.985},
        {"latitude": 13.0830, "longitude": 100.984},
    ]
    _create_boundary(client, admin, farm_name="MapFarm", boundary=pts)
    r = client.get("/api/v1/farms/map", headers=admin)
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["farm_boundary"] is not None
    assert body["farm_boundary"]["farm_name"] == "MapFarm"


def test_location_overview_integration(client, seed_users):
    admin = _token(client, "adminuser")
    r = client.get("/api/v1/dashboard/location-overview", headers=admin)
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["integration"]["module"] == "M07"
    assert body["integration"]["status"] == "available"


def test_unauth_location_overview(client, seed_users):
    r = client.get("/api/v1/dashboard/location-overview")
    assert r.status_code == 401, r.text
