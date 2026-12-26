"""M07 GPS tracking and farm mapping API tests."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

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


FARM_A = [
    {"latitude": 13.0800, "longitude": 100.9800},
    {"latitude": 13.0800, "longitude": 100.9820},
    {"latitude": 13.0820, "longitude": 100.9820},
    {"latitude": 13.0820, "longitude": 100.9800},
]

INNER_A = [
    {"latitude": 13.0804, "longitude": 100.9804},
    {"latitude": 13.0804, "longitude": 100.9814},
    {"latitude": 13.0814, "longitude": 100.9814},
    {"latitude": 13.0814, "longitude": 100.9804},
]

SMALL_SHIFT = [
    {"latitude": 13.0800, "longitude": 100.9800},
    {"latitude": 13.0800, "longitude": 100.9808},
    {"latitude": 13.0808, "longitude": 100.9808},
    {"latitude": 13.0808, "longitude": 100.9800},
]

EXPANDED = [
    {"latitude": 13.0800, "longitude": 100.9800},
    {"latitude": 13.0800, "longitude": 100.9830},
    {"latitude": 13.0830, "longitude": 100.9830},
    {"latitude": 13.0830, "longitude": 100.9800},
]


def _robot_and_device(client, admin, name="Gps"):
    rr = client.post(
        "/api/v1/robots", headers=admin, json={"name": f"{name} Robot", "current_password": PASSWORD}
    )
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


def _gps_post(client, did, secret, msg_id, ts=None, **extra):
    body = {
        "schema_version": "1",
        "msg_id": msg_id,
        "ts": ts or datetime.now(timezone.utc).isoformat(),
        "latitude": 13.0810,
        "longitude": 100.9810,
        "accuracy_meters": 4.0,
        "fix_quality": "3d",
    }
    body.update(extra)
    return client.post(
        f"/api/v1/devices/{did}/location",
        headers={"X-Device-Id": did, "X-Device-Secret": secret},
        json=body,
    )


def test_boundary_patch_zone_guard_delete_and_zone_geometry_update(client, seed_users, db):
    from sqlalchemy import select

    from app.models.location import FarmBoundary, SensorPosition

    admin = _token(client, "adminuser")
    r = _create_boundary(client, admin, farm_name="Edit Farm", boundary=FARM_A)
    assert r.status_code == 201, r.text
    farm_id = r.json()["farm_boundary_id"]

    # Metadata-only update keeps the boundary revision.
    meta = client.patch(
        "/api/v1/farms/boundary",
        headers=admin,
        json={"farm_name": "Renamed Farm", "utara_number": "UT-42"},
    )
    assert meta.status_code == 200, meta.text
    assert meta.json()["farm_name"] == "Renamed Farm"
    assert meta.json()["utara_number"] == "UT-42"
    assert meta.json()["revision"] == 1

    zr = client.post("/api/v1/farms/zones", headers=admin, json={"name": "Keep", "boundary": INNER_A})
    assert zr.status_code == 201, zr.text
    zid = zr.json()["zone_id"]

    # A boundary change that leaves an active zone outside is rejected.
    shrink = client.patch(
        "/api/v1/farms/boundary",
        headers=admin,
        json={"boundary": SMALL_SHIFT, "change_reason": "Shrink"},
    )
    assert shrink.status_code == 409, shrink.text
    assert shrink.json()["error"] == "zones_outside_new_boundary"

    # Zone geometry update is validated and recalculates area.
    outside_zone = [
        {"latitude": 13.0800, "longitude": 100.9800},
        {"latitude": 13.0800, "longitude": 100.9850},
        {"latitude": 13.0850, "longitude": 100.9850},
        {"latitude": 13.0850, "longitude": 100.9800},
    ]
    bad_zone = client.patch(
        f"/api/v1/farms/zones/{zid}",
        headers=admin,
        json={"boundary": outside_zone},
    )
    assert bad_zone.status_code == 422, bad_zone.text
    new_zone = [
        {"latitude": 13.0802, "longitude": 100.9802},
        {"latitude": 13.0802, "longitude": 100.9806},
        {"latitude": 13.0806, "longitude": 100.9806},
        {"latitude": 13.0806, "longitude": 100.9802},
    ]
    zu = client.patch(f"/api/v1/farms/zones/{zid}", headers=admin, json={"boundary": new_zone})
    assert zu.status_code == 200, zu.text
    assert zu.json()["area_sqm"] < zr.json()["area_sqm"]

    # Expanded boundary update creates a revision.
    expand = client.patch(
        "/api/v1/farms/boundary",
        headers=admin,
        json={"boundary": EXPANDED, "change_reason": "Expand field"},
    )
    assert expand.status_code == 200, expand.text
    assert expand.json()["revision"] == 2
    assert expand.json()["status"] == "draft"
    revs = client.get("/api/v1/farms/boundary/revisions", headers=admin)
    assert revs.status_code == 200
    assert len(revs.json()) == 1
    assert revs.json()[0]["revision"] == 1

    # Sensor position linked to the farm loses the link on boundary delete.
    dev_r = _create_device(client, admin)
    assert dev_r.status_code == 201
    did = dev_r.json()["device_id"]
    pos = client.put(
        f"/api/v1/devices/{did}/position",
        headers=admin,
        json={"latitude": 13.0805, "longitude": 100.9805, "farm_zone_id": zid},
    )
    assert pos.status_code == 200, pos.text

    deleted = client.delete("/api/v1/farms/boundary", headers=admin)
    assert deleted.status_code == 200, deleted.text
    assert deleted.json() == {"deleted": True, "farm_boundary_id": farm_id}
    assert client.get("/api/v1/farms/boundary", headers=admin).status_code == 404
    assert client.get("/api/v1/farms/zones", headers=admin).json() == []
    assert client.get("/api/v1/farms/boundary/revisions", headers=admin).json() == []
    assert db.scalars(select(FarmBoundary).where(FarmBoundary.id == farm_id)).first() is None
    sp = db.scalars(select(SensorPosition).where(SensorPosition.farm_zone_id.is_(None))).first()
    assert sp is not None


def test_gps_out_of_order_replay_and_no_fix_rejected(client, seed_users):
    admin = _token(client, "adminuser")
    robot_uid, did, secret = _robot_and_device(client, admin)
    now = datetime.now(timezone.utc)
    assert _gps_post(client, did, secret, "gps-order-0001", ts=now.isoformat()).status_code == 200

    older = (now - timedelta(seconds=60)).isoformat()
    out_of_order = _gps_post(client, did, secret, "gps-order-0002", ts=older)
    assert out_of_order.status_code == 409, out_of_order.text
    assert out_of_order.json()["error"] == "out_of_order_timestamp"

    replay = _gps_post(client, did, secret, "gps-order-0001", ts=now.isoformat())
    assert replay.status_code == 409, replay.text
    assert replay.json()["error"] == "replay_detected"

    no_fix = _gps_post(
        client, did, secret, "gps-order-0003", ts=(now + timedelta(seconds=1)).isoformat(), fix_quality="none"
    )
    assert no_fix.status_code == 422, no_fix.text
    assert no_fix.json()["error"] == "no_gps_fix"

    hist = client.get(f"/api/v1/robots/{robot_uid}/locations", headers=admin)
    assert hist.status_code == 200
    assert hist.json()["total"] == 1


def test_farm_map_states_and_m03_online_status(client, seed_users, db):
    from datetime import timedelta

    from sqlalchemy import select

    from app.models.device import Device
    from app.models.location import RobotLocation

    admin = _token(client, "adminuser")
    _create_boundary(client, admin, farm_name="State Farm", boundary=FARM_A)

    # Robot without an associated device -> unknown state, no location.
    rr0 = client.post(
        "/api/v1/robots", headers=admin, json={"name": "No Device", "current_password": PASSWORD}
    )
    assert rr0.status_code == 201
    uid_unknown = rr0.json()["robot_uid"]

    uid, did, secret = _robot_and_device(client, admin, name="State")
    hb = client.post(
        f"/api/v1/devices/{did}/heartbeat",
        headers={"X-Device-Id": did, "X-Device-Secret": secret},
        json={"message_id": "hb-state-0001"},
    )
    assert hb.status_code == 200, hb.text

    mp = client.get("/api/v1/farms/map", headers=admin)
    assert mp.status_code == 200, mp.text
    robots = {r["robot_uid"]: r for r in mp.json()["robots"]}
    assert robots[uid_unknown]["location_status"] == "unknown"
    assert robots[uid_unknown]["latest_location"] is None
    assert robots[uid]["location_status"] == "no_fix"
    assert robots[uid]["online"] is True

    assert _gps_post(client, did, secret, "gps-state-0001").status_code == 200
    mp2 = client.get("/api/v1/farms/map", headers=admin)
    robots2 = {r["robot_uid"]: r for r in mp2.json()["robots"]}
    assert robots2[uid]["location_status"] == "online"
    latest = robots2[uid]["latest_location"]
    assert latest["location_status"] == "online"
    assert latest["robot_online"] is True
    assert latest["freshness"] == "fresh"

    ov = client.get("/api/v1/dashboard/location-overview", headers=admin)
    assert ov.status_code == 200, ov.text
    latest_ov = ov.json()["latest_robot_location"]
    assert latest_ov["robot_uid"] == uid
    assert latest_ov["online"] is True
    assert latest_ov["location_status"] == "online"
    assert latest_ov["freshness"] == "fresh"

    # Backdate both location and heartbeat -> stale location + offline robot.
    old = datetime.now(timezone.utc) - timedelta(seconds=900)
    rl = db.scalars(select(RobotLocation).where(RobotLocation.message_id == "gps-state-0001")).one()
    rl.received_at = old
    rl.device_timestamp = old
    dev = db.scalars(select(Device).where(Device.device_id == did)).one()
    dev.last_seen_at = old
    db.commit()

    mp3 = client.get("/api/v1/farms/map", headers=admin)
    robots3 = {r["robot_uid"]: r for r in mp3.json()["robots"]}
    assert robots3[uid]["location_status"] == "offline"
    assert robots3[uid]["latest_location"]["freshness"] == "stale"
    assert robots3[uid]["latest_location"]["location_status"] == "offline"
    ov3 = client.get("/api/v1/dashboard/location-overview", headers=admin)
    assert ov3.json()["freshness"] == "stale"
    assert ov3.json()["latest_robot_location"]["online"] is False


def test_m11_digital_twin_reads_m07_gps_state(client, seed_users):
    admin = _token(client, "adminuser")
    br = _create_boundary(client, admin, farm_name="Twin Farm", boundary=FARM_A)
    assert br.status_code == 201
    farm_id = br.json()["farm_boundary_id"]
    uid, did, secret = _robot_and_device(client, admin, name="Twin")
    assert client.post(
        f"/api/v1/devices/{did}/heartbeat",
        headers={"X-Device-Id": did, "X-Device-Secret": secret},
        json={"message_id": "hb-twin-0001"},
    ).status_code == 200
    assert _gps_post(client, did, secret, "gps-twin-0001", latitude=13.0811, longitude=100.9812).status_code == 200

    state = client.get(f"/api/v1/digital-twin/farms/{farm_id}/state", headers=admin)
    assert state.status_code == 200, state.text
    body = state.json()
    twin_robot = next(r for r in body["robots"] if r["robot_uid"] == uid)
    assert twin_robot["gps"]["location_available"] is True
    assert twin_robot["gps"]["latitude"] == 13.0811
    assert twin_robot["gps"]["longitude"] == 100.9812
    assert twin_robot["gps"]["freshness"] == "fresh"
