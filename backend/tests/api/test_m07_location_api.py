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


def test_boundary_update_creates_revision_and_verify_resets(client, seed_users):
    admin = _token(client, "adminuser")
    pts = [
        {"latitude": 13.0800, "longitude": 100.9800},
        {"latitude": 13.0800, "longitude": 100.9810},
        {"latitude": 13.0810, "longitude": 100.9810},
        {"latitude": 13.0810, "longitude": 100.9800},
    ]
    r1 = _create_boundary(client, admin, farm_name="Rev Farm", boundary=pts)
    assert r1.status_code == 201
    assert r1.json()["revision"] == 1

    rv = client.post("/api/v1/farms/boundary/verify", headers=admin, json={"current_password": PASSWORD})
    assert rv.status_code == 200
    assert rv.json()["status"] == "verified"

    pts2 = [
        {"latitude": 13.0800, "longitude": 100.9800},
        {"latitude": 13.0800, "longitude": 100.9820},
        {"latitude": 13.0820, "longitude": 100.9820},
        {"latitude": 13.0820, "longitude": 100.9800},
    ]
    r2 = client.post(
        "/api/v1/farms/boundary",
        headers=admin,
        json={"farm_name": "Rev Farm v2", "boundary": pts2, "change_reason": "Expanded north field"},
    )
    assert r2.status_code == 201, r2.text
    assert r2.json()["revision"] == 2
    assert r2.json()["status"] == "draft"
    assert r2.json()["area_sqm"] > r1.json()["area_sqm"]

    revs = client.get("/api/v1/farms/boundary/revisions", headers=admin)
    assert revs.status_code == 200
    assert len(revs.json()) == 1
    assert revs.json()[0]["revision"] == 1
    assert revs.json()[0]["status"] == "verified"


def test_zone_update_deactivate_and_duplicate_conflict(client, seed_users):
    admin = _token(client, "adminuser")
    pts = [
        {"latitude": 13.0800, "longitude": 100.9800},
        {"latitude": 13.0800, "longitude": 100.9820},
        {"latitude": 13.0820, "longitude": 100.9820},
        {"latitude": 13.0820, "longitude": 100.9800},
    ]
    _create_boundary(client, admin, farm_name="ZoneOpsFarm", boundary=pts)
    z1 = client.post("/api/v1/farms/zones", headers=admin, json={"name": "Plot A", "crop": "rice", "boundary": pts})
    assert z1.status_code == 201, z1.text
    zid = z1.json()["zone_id"]

    dup = client.post("/api/v1/farms/zones", headers=admin, json={"name": "Plot A", "boundary": pts})
    assert dup.status_code == 409, dup.text

    upd = client.patch(f"/api/v1/farms/zones/{zid}", headers=admin, json={"crop": "wheat", "zone_type": "irrigated"})
    assert upd.status_code == 200, upd.text
    assert upd.json()["crop"] == "wheat"
    assert upd.json()["zone_type"] == "irrigated"

    deact = client.delete(f"/api/v1/farms/zones/{zid}", headers=admin)
    assert deact.status_code == 200, deact.text
    assert deact.json()["status"] == "inactive"


def test_location_overview_and_map_with_populated_robot_data(client, seed_users):
    admin = _token(client, "adminuser")
    pts = [
        {"latitude": 13.0800, "longitude": 100.9800},
        {"latitude": 13.0800, "longitude": 100.9820},
        {"latitude": 13.0820, "longitude": 100.9820},
        {"latitude": 13.0820, "longitude": 100.9800},
    ]
    _create_boundary(client, admin, farm_name="FullMap", boundary=pts)
    robot_r = _create_robot(client, admin)
    robot_uid = robot_r.json()["robot_uid"]
    dev_r = _create_device(client, admin, robot_uid=robot_uid)
    did = dev_r.json()["device_id"]
    secret = dev_r.json()["device_secret"]

    assert client.put(
        f"/api/v1/devices/{did}/position",
        headers=admin,
        json={"latitude": 13.0805, "longitude": 100.9805, "verify": True, "current_password": PASSWORD},
    ).status_code == 200

    assert client.post(
        f"/api/v1/devices/{did}/location",
        headers={"X-Device-Id": did, "X-Device-Secret": secret},
        json={
            "schema_version": "1",
            "msg_id": "gps-full-0001",
            "ts": datetime.now(timezone.utc).isoformat(),
            "latitude": 13.0812,
            "longitude": 100.9813,
            "accuracy_meters": 2.5,
            "fix_quality": "3d",
        },
    ).status_code == 200

    ov = client.get("/api/v1/dashboard/location-overview", headers=admin)
    assert ov.status_code == 200, ov.text
    ov_body = ov.json()
    assert ov_body["farm_boundary_available"] is True
    assert ov_body["sensor_count"] == 1
    assert ov_body["location_available"] is True
    assert ov_body["freshness"] == "fresh"
    assert ov_body["latest_robot_location"]["robot_uid"] == robot_uid

    mp = client.get("/api/v1/farms/map", headers=admin)
    assert mp.status_code == 200, mp.text
    mp_body = mp.json()
    assert mp_body["robot_locations_count"] == 1
    assert len(mp_body["sensor_positions"]) == 1
    assert mp_body["sensor_positions"][0]["status"] == "verified"

    hist_bad = client.get(
        f"/api/v1/robots/{robot_uid}/locations",
        params={"since": "2026-12-26T10:00:00Z", "until": "2026-12-26T09:00:00Z"},
        headers=admin,
    )
    assert hist_bad.status_code == 422, hist_bad.text
