"""Functional API tests for M04 Soil Monitoring."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

from sqlalchemy import select

from app.models.soil import SoilReading
from tests.conftest import PASSWORD, auth_headers, login


def _token(client, username):
    response = login(client, username)
    assert response.status_code == 200, response.text
    return auth_headers(response.json()["access_token"])


def _robot(client, admin, name="Soil Rover", **overrides):
    payload = {"name": name, "current_password": PASSWORD}
    payload.update(overrides)
    response = client.post("/api/v1/robots", headers=admin, json=payload)
    assert response.status_code == 201, response.text
    return response.json()


def _device(client, admin, name="Soil Node", robot_uid=None, **overrides):
    payload = {"name": name, "current_password": PASSWORD}
    if robot_uid is not None:
        payload["robot_uid"] = robot_uid
    payload.update(overrides)
    response = client.post("/api/v1/devices", headers=admin, json=payload)
    assert response.status_code == 201, response.text
    return response.json()


def _assign(client, admin, robot_uid, user_id):
    response = client.post(
        f"/api/v1/robots/{robot_uid}/users",
        headers=admin,
        json={"user_id": user_id, "current_password": PASSWORD},
    )
    assert response.status_code == 201, response.text


def _telemetry(
    client,
    device_id,
    secret,
    msg_id,
    *,
    moisture=42.5,
    ph=6.8,
    source="measured",
    schema_version="1",
    ts=None,
    expect=200,
):
    payload = {
        "schema_version": schema_version,
        "msg_id": msg_id,
        "ts": (ts or datetime.now(timezone.utc)).isoformat(),
        "source": source,
    }
    if moisture is not None:
        payload["soil_moisture_percent"] = moisture
    if ph is not None:
        payload["soil_ph"] = ph
    response = client.post(
        f"/api/v1/devices/{device_id}/soil-telemetry",
        headers={"X-Device-Id": device_id, "X-Device-Secret": secret},
        json=payload,
    )
    assert response.status_code == expect, response.text
    return response.json()


def test_ingest_stores_raw_values_source_and_utc(client, seed_users, db_factory):
    admin = _token(client, "adminuser")
    robot = _robot(client, admin)
    device = _device(client, admin, robot_uid=robot["robot_uid"])
    device_ts = datetime.now(timezone.utc).replace(microsecond=0)

    body = _telemetry(
        client,
        device["device_id"],
        device["device_secret"],
        "msg-soil-0001",
        moisture=42.5,
        ph=6.8,
        ts=device_ts,
    )
    assert body["accepted"] is True
    assert body["device_id"] == device["device_id"]
    assert body["message_id"] == "msg-soil-0001"
    assert body["schema_version"] == "1"
    assert body["source"] == "measured"
    assert body["soil_moisture_raw"] == 42.5
    assert body["soil_ph_raw"] == 6.8
    # No calibration exists yet, so calibrated values stay null.
    assert body["soil_moisture_calibrated"] is None
    assert body["soil_ph_calibrated"] is None
    assert body["calibration_date"] is None
    recorded = datetime.fromisoformat(
        body["recorded_at"].replace("Z", "+00:00")
    )
    received = datetime.fromisoformat(
        body["received_at"].replace("Z", "+00:00")
    )
    assert recorded.utcoffset() == timedelta(0)
    assert received.utcoffset() == timedelta(0)

    with db_factory() as session:
        stored = session.scalars(select(SoilReading)).all()
    assert len(stored) == 1
    assert stored[0].schema_version == "1"
    assert stored[0].source == "measured"

    # Accepted telemetry updates device last-seen time (FR-M02-02).
    status = client.get(
        f"/api/v1/devices/{device['device_id']}/status", headers=admin
    )
    assert status.status_code == 200, status.text
    assert status.json()["online"] is True
    assert status.json()["last_seen_at"] is not None

    # A simulator device must label its data as simulated; a rover must label
    # its data as measured (AR-08 / SEC-344).
    simulator = _device(
        client,
        admin,
        name="Soil Simulator",
        device_type="simulator",
        robot_uid=robot["robot_uid"],
    )
    sim_body = _telemetry(
        client,
        simulator["device_id"],
        simulator["device_secret"],
        "msg-soil-0002",
        source="simulated",
    )
    assert sim_body["source"] == "simulated"
    _telemetry(
        client,
        simulator["device_id"],
        simulator["device_secret"],
        "msg-soil-0003",
        source="measured",
        expect=422,
    )
    _telemetry(
        client,
        device["device_id"],
        device["device_secret"],
        "msg-soil-0004",
        source="simulated",
        expect=422,
    )

    # A reading with only one sensor value keeps the other value null.
    partial = _telemetry(
        client,
        device["device_id"],
        device["device_secret"],
        "msg-soil-0005",
        moisture=31.0,
        ph=None,
    )
    assert partial["soil_moisture_raw"] == 31.0
    assert partial["soil_ph_raw"] is None


def test_ingest_validation_and_replay_rejections_store_nothing(
    client, seed_users, db_factory
):
    admin = _token(client, "adminuser")
    device = _device(client, admin, name="Validation Node")
    device_id = device["device_id"]
    secret = device["device_secret"]
    now = datetime.now(timezone.utc)

    bad_payloads = [
        {"schema_version": "2", "msg_id": "msg-bad-0001", "ts": now.isoformat(), "source": "measured", "soil_moisture_percent": 40},
        {"schema_version": "1", "msg_id": "msg-bad-0002", "ts": now.isoformat(), "source": "measured", "soil_moisture_percent": 101},
        {"schema_version": "1", "msg_id": "msg-bad-0003", "ts": now.isoformat(), "source": "measured", "soil_ph": 14.5},
        {"schema_version": "1", "msg_id": "msg-bad-0004", "ts": now.isoformat(), "source": "measured"},
        {"schema_version": "1", "msg_id": "msg-bad-0005", "ts": now.isoformat(), "source": "measured", "soil_ph": 7, "extra": "no"},
        {"schema_version": "1", "msg_id": "bad", "ts": now.isoformat(), "source": "measured", "soil_ph": 7},
        {"schema_version": "1", "msg_id": "msg-bad-0006", "source": "measured", "soil_ph": 7},
        {
            "schema_version": "1",
            "msg_id": "msg-bad-0007",
            "ts": (now - timedelta(hours=2)).isoformat(),
            "source": "measured",
            "soil_ph": 7,
        },
    ]
    for payload in bad_payloads:
        response = client.post(
            f"/api/v1/devices/{device_id}/soil-telemetry",
            headers={"X-Device-Id": device_id, "X-Device-Secret": secret},
            json=payload,
        )
        assert response.status_code == 422, (payload, response.text)
        assert "internal" not in response.text.lower()

    # Device authentication: missing headers, wrong secret, mismatched header,
    # unknown device and disabled device are rejected without storing data.
    missing = client.post(
        f"/api/v1/devices/{device_id}/soil-telemetry",
        json={"schema_version": "1", "msg_id": "msg-auth-0001", "ts": now.isoformat(), "source": "measured", "soil_ph": 7},
    )
    assert missing.status_code == 401
    assert missing.json()["error"] == "invalid_device_credentials"

    _telemetry(
        client,
        device_id,
        "wrong-secret-value",
        "msg-auth-0002",
        expect=401,
    )
    mismatch = client.post(
        f"/api/v1/devices/{device_id}/soil-telemetry",
        headers={"X-Device-Id": "dev-otherdevice01", "X-Device-Secret": secret},
        json={"schema_version": "1", "msg_id": "msg-auth-0003", "ts": now.isoformat(), "source": "measured", "soil_ph": 7},
    )
    assert mismatch.status_code == 401
    unknown = client.post(
        "/api/v1/devices/dev-doesnotexist01/soil-telemetry",
        headers={"X-Device-Id": "dev-doesnotexist01", "X-Device-Secret": secret},
        json={"schema_version": "1", "msg_id": "msg-auth-0004", "ts": now.isoformat(), "source": "measured", "soil_ph": 7},
    )
    assert unknown.status_code == 401

    with db_factory() as session:
        assert session.scalars(select(SoilReading)).all() == []

    # First accepted reading is stored; the same msg_id is rejected as replay.
    _telemetry(client, device_id, secret, "msg-replay-0001")
    _telemetry(client, device_id, secret, "msg-replay-0001", expect=409)
    with db_factory() as session:
        rows = session.scalars(select(SoilReading)).all()
    assert len(rows) == 1

    # Disabling the device blocks further ingest (SEC-316).
    disabled = client.patch(
        f"/api/v1/devices/{device_id}/status",
        headers=admin,
        json={"status": "inactive", "current_password": PASSWORD},
    )
    assert disabled.status_code == 200, disabled.text
    _telemetry(client, device_id, secret, "msg-auth-0005", expect=401)


def test_latest_calibration_and_stale_marking(client, seed_users, db_factory):
    admin = _token(client, "adminuser")
    viewer = _token(client, "vieweruser")
    robot_a = _robot(client, admin, name="Soil Farm A")
    robot_b = _robot(client, admin, name="Soil Farm B")
    device_a = _device(client, admin, name="Soil A Node", robot_uid=robot_a["robot_uid"])
    device_b = _device(client, admin, name="Soil B Node", robot_uid=robot_b["robot_uid"])
    device_c = _device(client, admin, name="Loose Soil Node")
    _assign(client, admin, robot_a["robot_uid"], seed_users["viewer"]["id"])

    _telemetry(
        client,
        device_a["device_id"],
        device_a["device_secret"],
        "msg-latest-0001",
        moisture=50.0,
        ph=7.0,
    )
    _telemetry(
        client,
        device_b["device_id"],
        device_b["device_secret"],
        "msg-latest-0002",
        moisture=33.0,
        ph=5.5,
    )

    admin_latest = client.get("/api/v1/soil/latest", headers=admin)
    assert admin_latest.status_code == 200, admin_latest.text
    body = admin_latest.json()
    assert body["total"] == 3
    assert body["stale_timeout_seconds"] == 30
    by_id = {item["device_id"]: item for item in body["items"]}
    item_a = by_id[device_a["device_id"]]
    assert item_a["soil_moisture_raw"] == 50.0
    assert item_a["soil_ph_raw"] == 7.0
    assert item_a["soil_moisture_calibrated"] is None
    assert item_a["calibration_configured"] is False
    assert item_a["source"] == "measured"
    assert item_a["schema_version"] == "1"
    assert item_a["freshness_status"] == "fresh"
    assert item_a["stale"] is False
    assert item_a["sensor_available"] is True
    assert item_a["associated_robot_uid"] == robot_a["robot_uid"]
    assert item_a["age_seconds"] is not None
    item_c = by_id[device_c["device_id"]]
    assert item_c["freshness_status"] == "no_data"
    assert item_c["sensor_available"] is False
    assert item_c["soil_moisture_raw"] is None
    assert item_c["recorded_at"] is None
    assert item_c["calibration_configured"] is False
    assert item_c["stale"] is False

    # Non-admins see only devices on their assigned robots.
    viewer_latest = client.get("/api/v1/soil/latest", headers=viewer)
    assert viewer_latest.status_code == 200, viewer_latest.text
    viewer_body = viewer_latest.json()
    assert [item["device_id"] for item in viewer_body["items"]] == [device_a["device_id"]]
    assert viewer_body["total"] == 1
    assert device_b["device_id"] not in viewer_latest.text
    assert device_c["device_id"] not in viewer_latest.text

    # Configure calibration, then a new reading stores calibrated values.
    calibrated_at = datetime(2026, 12, 20, 9, 0, tzinfo=timezone.utc)
    calibration = client.post(
        f"/api/v1/devices/{device_a['device_id']}/soil/calibration",
        headers=admin,
        json={
            "moisture_slope": 1.1,
            "moisture_offset": -2.0,
            "ph_slope": 0.9,
            "ph_offset": 0.5,
            "calibrated_at": calibrated_at.isoformat(),
            "current_password": PASSWORD,
        },
    )
    assert calibration.status_code == 200, calibration.text
    cal_body = calibration.json()
    assert cal_body["configured"] is True
    assert cal_body["moisture_slope"] == 1.1

    _telemetry(
        client,
        device_a["device_id"],
        device_a["device_secret"],
        "msg-latest-0003",
        moisture=50.0,
        ph=7.0,
    )
    latest = client.get("/api/v1/soil/latest", headers=admin).json()
    item_a = {item["device_id"]: item for item in latest["items"]}[device_a["device_id"]]
    assert item_a["soil_moisture_raw"] == 50.0
    assert item_a["soil_moisture_calibrated"] == 53.0
    assert item_a["soil_ph_raw"] == 7.0
    assert item_a["soil_ph_calibrated"] == 6.8
    assert item_a["calibration_configured"] is True
    assert item_a["calibration_date"] is not None
    assert datetime.fromisoformat(
        item_a["calibration_date"].replace("Z", "+00:00")
    ) == calibrated_at

    current = client.get(
        f"/api/v1/devices/{device_a['device_id']}/soil/calibration", headers=viewer
    )
    assert current.status_code == 200, current.text
    assert current.json()["configured"] is True
    assert current.json()["ph_offset"] == 0.5

    # Dashboard soil overview uses M04 data and shows calibrated values plus
    # raw values, with honest missing data for the loose device.
    overview = client.get("/api/v1/dashboard/soil-overview", headers=admin)
    assert overview.status_code == 200, overview.text
    overview_body = overview.json()
    assert overview_body["integration"]["module"] == "M04"
    assert overview_body["integration"]["status"] == "available"
    assert overview_body["integration"]["last_updated"] is not None
    assert overview_body["total"] == 3
    overview_by_id = {
        item["device_id"]: item for item in overview_body["latest_readings"]
    }
    assert overview_by_id[device_a["device_id"]]["soil_moisture_percent"] == 53.0
    assert overview_by_id[device_a["device_id"]]["soil_moisture_raw"] == 50.0
    assert overview_by_id[device_a["device_id"]]["freshness_status"] == "fresh"
    assert overview_by_id[device_c["device_id"]]["sensor_available"] is False
    assert overview_by_id[device_c["device_id"]]["recorded_at"] is None

    viewer_overview = client.get("/api/v1/dashboard/soil-overview", headers=viewer)
    assert viewer_overview.status_code == 200
    assert [item["device_id"] for item in viewer_overview.json()["latest_readings"]] == [
        device_a["device_id"]
    ]

    summary = client.get("/api/v1/dashboard/summary", headers=admin).json()
    sources = {item["module"]: item for item in summary["data_sources"]}
    assert sources["M04"]["status"] == "available"
    assert sources["M04"]["last_updated"] is not None

    # Old readings become stale after the configurable timeout.
    with db_factory() as session:
        for row in session.scalars(select(SoilReading)).all():
            row.received_at = datetime.now(timezone.utc) - timedelta(minutes=5)
        session.commit()
    stale_latest = client.get("/api/v1/soil/latest", headers=admin).json()
    stale_a = {
        item["device_id"]: item for item in stale_latest["items"]
    }[device_a["device_id"]]
    assert stale_a["stale"] is True
    assert stale_a["freshness_status"] == "stale"
    assert stale_a["age_seconds"] >= 300
    stale_overview = client.get("/api/v1/dashboard/soil-overview", headers=admin).json()
    stale_overview_a = {
        item["device_id"]: item for item in stale_overview["latest_readings"]
    }[device_a["device_id"]]
    assert stale_overview_a["stale"] is True
    assert stale_overview_a["freshness_status"] == "stale"

    # A disabled device is reported as disabled, never fresh.
    disabled = client.patch(
        f"/api/v1/devices/{device_a['device_id']}/status",
        headers=admin,
        json={"status": "inactive", "current_password": PASSWORD},
    )
    assert disabled.status_code == 200, disabled.text
    disabled_latest = client.get("/api/v1/soil/latest", headers=admin).json()
    disabled_a = {
        item["device_id"]: item for item in disabled_latest["items"]
    }[device_a["device_id"]]
    assert disabled_a["freshness_status"] == "disabled"
    assert disabled_a["stale"] is False


def test_device_history_range_filters_and_pagination(client, seed_users):
    admin = _token(client, "adminuser")
    viewer = _token(client, "vieweruser")
    robot = _robot(client, admin, name="History Soil Rover")
    device = _device(client, admin, name="History Soil Node", robot_uid=robot["robot_uid"])
    _assign(client, admin, robot["robot_uid"], seed_users["viewer"]["id"])
    base = datetime.now(timezone.utc).replace(microsecond=0) - timedelta(seconds=40)
    for index in range(5):
        _telemetry(
            client,
            device["device_id"],
            device["device_secret"],
            f"msg-hist-{index:04d}",
            moisture=20.0 + index,
            ph=6.0 + index / 10,
            ts=base + timedelta(seconds=index * 10),
        )

    history = client.get(
        f"/api/v1/devices/{device['device_id']}/soil/readings", headers=admin
    )
    assert history.status_code == 200, history.text
    body = history.json()
    assert body["device_id"] == device["device_id"]
    assert body["total"] == 5
    assert body["limit"] == 20 and body["offset"] == 0
    moisture = [item["soil_moisture_raw"] for item in body["items"]]
    assert moisture == [24.0, 23.0, 22.0, 21.0, 20.0]
    assert all(item["source"] == "measured" for item in body["items"])
    assert all(item["schema_version"] == "1" for item in body["items"])

    page_one = client.get(
        f"/api/v1/devices/{device['device_id']}/soil/readings?limit=2&offset=0",
        headers=admin,
    ).json()
    page_two = client.get(
        f"/api/v1/devices/{device['device_id']}/soil/readings?limit=2&offset=2",
        headers=admin,
    ).json()
    assert len(page_one["items"]) == 2
    assert len(page_two["items"]) == 2
    assert {item["message_id"] for item in page_one["items"]}.isdisjoint(
        {item["message_id"] for item in page_two["items"]}
    )
    assert page_one["total"] == page_two["total"] == 5

    range_from = (base + timedelta(seconds=10)).isoformat()
    range_to = (base + timedelta(seconds=30)).isoformat()
    ranged = client.get(
        f"/api/v1/devices/{device['device_id']}/soil/readings",
        headers=admin,
        params={"from": range_from, "to": range_to},
    )
    assert ranged.status_code == 200, ranged.text
    assert ranged.json()["total"] == 3
    assert [item["soil_moisture_raw"] for item in ranged.json()["items"]] == [
        23.0,
        22.0,
        21.0,
    ]

    # The viewer with robot access can read history; an unknown device is 404.
    viewer_history = client.get(
        f"/api/v1/devices/{device['device_id']}/soil/readings", headers=viewer
    )
    assert viewer_history.status_code == 200, viewer_history.text
    assert viewer_history.json()["total"] == 5
    assert (
        client.get(
            "/api/v1/devices/dev-doesnotexist01/soil/readings", headers=admin
        ).status_code
        == 404
    )

    # Invalid ranges, dates, bounds and unknown parameters return 422.
    bad = [
        {"from": range_to, "to": range_from},
        {"from": "not-a-date"},
        {"limit": 0},
        {"limit": 101},
        {"offset": -1},
    ]
    for params in bad:
        response = client.get(
            f"/api/v1/devices/{device['device_id']}/soil/readings",
            headers=admin,
            params=params,
        )
        assert response.status_code == 422, (params, response.text)


def test_thresholds_per_device_and_crop_profiles(client, seed_users, db_factory):
    admin = _token(client, "adminuser")
    operator = _token(client, "operatoruser")
    viewer = _token(client, "vieweruser")
    robot = _robot(client, admin, name="Threshold Soil Rover")
    device = _device(client, admin, name="Threshold Soil Node", robot_uid=robot["robot_uid"])
    _assign(client, admin, robot["robot_uid"], seed_users["viewer"]["id"])

    profiles = client.get("/api/v1/soil/crop-profiles", headers=viewer)
    assert profiles.status_code == 200, profiles.text
    body = profiles.json()
    assert body["total"] == 7
    codes = [item["crop_code"] for item in body["items"]]
    assert codes == ["CR-SC", "CR-PD", "CR-GN", "CR-TU", "CR-CH", "CR-JW", "CR-TB"]
    assert all(item["configured"] is False for item in body["items"])
    assert all(item["moisture_min_percent"] is None for item in body["items"])

    updated = client.put(
        "/api/v1/soil/crop-profiles/CR-SC/thresholds",
        headers=admin,
        json={
            "moisture_min_percent": 35,
            "moisture_max_percent": 65,
            "ph_min": 5.5,
            "ph_max": 8.0,
            "current_password": PASSWORD,
        },
    )
    assert updated.status_code == 200, updated.text
    assert updated.json()["configured"] is True
    assert updated.json()["moisture_min_percent"] == 35
    assert updated.json()["crop_name"] == "Sugarcane"

    # Partial update keeps the other values.
    partial = client.put(
        "/api/v1/soil/crop-profiles/CR-SC/thresholds",
        headers=admin,
        json={"ph_max": 7.5, "current_password": PASSWORD},
    )
    assert partial.status_code == 200, partial.text
    assert partial.json()["ph_max"] == 7.5
    assert partial.json()["ph_min"] == 5.5
    assert partial.json()["moisture_min_percent"] == 35

    # Invalid bounds, unknown crop and non-admin writes are rejected.
    inverted = client.put(
        "/api/v1/soil/crop-profiles/CR-SC/thresholds",
        headers=admin,
        json={
            "moisture_min_percent": 70,
            "moisture_max_percent": 60,
            "current_password": PASSWORD,
        },
    )
    assert inverted.status_code == 422
    out_of_range = client.put(
        "/api/v1/soil/crop-profiles/CR-SC/thresholds",
        headers=admin,
        json={"moisture_min_percent": 150, "current_password": PASSWORD},
    )
    assert out_of_range.status_code == 422
    unknown_crop = client.put(
        "/api/v1/soil/crop-profiles/CR-XX/thresholds",
        headers=admin,
        json={"moisture_min_percent": 20, "current_password": PASSWORD},
    )
    assert unknown_crop.status_code == 404
    missing_reauth = client.put(
        "/api/v1/soil/crop-profiles/CR-SC/thresholds",
        headers=admin,
        json={"moisture_min_percent": 20},
    )
    assert missing_reauth.status_code == 422
    wrong_reauth = client.put(
        "/api/v1/soil/crop-profiles/CR-SC/thresholds",
        headers=admin,
        json={"moisture_min_percent": 20, "current_password": "WrongPass!2026"},
    )
    assert wrong_reauth.status_code == 403
    assert wrong_reauth.json()["error"] == "reauthentication_failed"
    for headers in (operator, viewer):
        denied = client.put(
            "/api/v1/soil/crop-profiles/CR-SC/thresholds",
            headers=headers,
            json={"moisture_min_percent": 20, "current_password": PASSWORD},
        )
        assert denied.status_code == 403

    # Device thresholds start unconfigured and merge on partial updates.
    initial = client.get(
        f"/api/v1/devices/{device['device_id']}/soil/thresholds", headers=viewer
    )
    assert initial.status_code == 200, initial.text
    assert initial.json()["configured"] is False
    assert initial.json()["moisture_min_percent"] is None

    device_update = client.put(
        f"/api/v1/devices/{device['device_id']}/soil/thresholds",
        headers=admin,
        json={
            "moisture_min_percent": 25,
            "moisture_max_percent": 55,
            "ph_min": 6.0,
            "ph_max": 7.5,
            "current_password": PASSWORD,
        },
    )
    assert device_update.status_code == 200, device_update.text
    assert device_update.json()["configured"] is True
    assert device_update.json()["moisture_min_percent"] == 25
    assert device_update.json()["updated_at"] is not None

    device_partial = client.put(
        f"/api/v1/devices/{device['device_id']}/soil/thresholds",
        headers=admin,
        json={"ph_min": 6.2, "current_password": PASSWORD},
    )
    assert device_partial.status_code == 200, device_partial.text
    assert device_partial.json()["ph_min"] == 6.2
    assert device_partial.json()["moisture_min_percent"] == 25
    assert device_partial.json()["moisture_max_percent"] == 55

    device_inverted = client.put(
        f"/api/v1/devices/{device['device_id']}/soil/thresholds",
        headers=admin,
        json={
            "moisture_min_percent": 60,
            "moisture_max_percent": 50,
            "current_password": PASSWORD,
        },
    )
    assert device_inverted.status_code == 422
    # The failed update did not change the stored values.
    check = client.get(
        f"/api/v1/devices/{device['device_id']}/soil/thresholds", headers=admin
    ).json()
    assert check["moisture_min_percent"] == 25
    assert (
        client.get(
            "/api/v1/devices/dev-doesnotexist01/soil/thresholds", headers=admin
        ).status_code
        == 404
    )

    # Threshold changes are recorded in the audit log.
    from app.models.audit import AuthAuditEvent

    with db_factory() as session:
        event_types = set(
            session.scalars(select(AuthAuditEvent.event_type)).all()
        )
    assert "soil_crop_profile_updated" in event_types
    assert "soil_device_thresholds_updated" in event_types
