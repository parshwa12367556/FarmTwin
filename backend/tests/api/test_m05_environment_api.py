"""Functional API tests for M05 Environmental Monitoring."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

from sqlalchemy import select

from app.models.environment import EnvironmentReading
from tests.conftest import PASSWORD, auth_headers, login


def _token(client, username):
    response = login(client, username)
    assert response.status_code == 200, response.text
    return auth_headers(response.json()["access_token"])


def _robot(client, admin, name="Env Rover", **overrides):
    payload = {"name": name, "current_password": PASSWORD}
    payload.update(overrides)
    response = client.post("/api/v1/robots", headers=admin, json=payload)
    assert response.status_code == 201, response.text
    return response.json()


def _device(client, admin, name="Env Node", robot_uid=None, **overrides):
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
    temperature=28.5,
    humidity=65.0,
    rain="dry",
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
    if temperature is not None:
        payload["temperature_c"] = temperature
    if humidity is not None:
        payload["humidity_percent"] = humidity
    if rain is not None:
        payload["rain_status"] = rain
    response = client.post(
        f"/api/v1/devices/{device_id}/environment-telemetry",
        headers={"X-Device-Id": device_id, "X-Device-Secret": secret},
        json=payload,
    )
    assert response.status_code == expect, response.text
    return response.json()


def test_ingest_stores_measurements_source_and_rejections(
    client, seed_users, db_factory
):
    admin = _token(client, "adminuser")
    robot = _robot(client, admin)
    device = _device(client, admin, robot_uid=robot["robot_uid"])
    device_id = device["device_id"]
    secret = device["device_secret"]
    device_ts = datetime.now(timezone.utc).replace(microsecond=0)

    body = _telemetry(
        client,
        device_id,
        secret,
        "msg-env-0001",
        temperature=28.5,
        humidity=65.0,
        rain="dry",
        ts=device_ts,
    )
    assert body["accepted"] is True
    assert body["device_id"] == device_id
    assert body["message_id"] == "msg-env-0001"
    assert body["schema_version"] == "1"
    assert body["source"] == "measured"
    assert body["temperature_c"] == 28.5
    assert body["humidity_percent"] == 65.0
    assert body["rain_status"] == "dry"
    recorded = datetime.fromisoformat(
        body["recorded_at"].replace("Z", "+00:00")
    )
    received = datetime.fromisoformat(
        body["received_at"].replace("Z", "+00:00")
    )
    assert recorded.utcoffset() == timedelta(0)
    assert received.utcoffset() == timedelta(0)

    with db_factory() as session:
        stored = session.scalars(select(EnvironmentReading)).all()
    assert len(stored) == 1
    assert stored[0].temperature_c == 28.5
    assert stored[0].humidity_percent == 65.0
    assert stored[0].rain_status == "dry"

    status = client.get(f"/api/v1/devices/{device_id}/status", headers=admin)
    assert status.status_code == 200, status.text
    assert status.json()["online"] is True

    simulator = _device(
        client,
        admin,
        name="Env Simulator",
        device_type="simulator",
        robot_uid=robot["robot_uid"],
    )
    sim_body = _telemetry(
        client,
        simulator["device_id"],
        simulator["device_secret"],
        "msg-env-0002",
        source="simulated",
    )
    assert sim_body["source"] == "simulated"
    _telemetry(
        client,
        simulator["device_id"],
        simulator["device_secret"],
        "msg-env-0003",
        source="measured",
        expect=422,
    )
    _telemetry(
        client,
        device_id,
        secret,
        "msg-env-0004",
        source="simulated",
        expect=422,
    )

    # Partial measurements are allowed and keep other values null.
    partial = _telemetry(
        client,
        device_id,
        secret,
        "msg-env-0005",
        temperature=None,
        humidity=70.0,
        rain=None,
    )
    assert partial["temperature_c"] is None
    assert partial["humidity_percent"] == 70.0
    assert partial["rain_status"] is None

    # DHT22 physical range rejection and unknown fields/units.
    now = datetime.now(timezone.utc)
    bad_payloads = [
        {"temperature_c": 80.1},
        {"temperature_c": -40.1},
        {"humidity_percent": 100.1},
        {"humidity_percent": -0.1},
        {"rain_status": "storm"},
        {"temperature_c": None, "humidity_percent": None, "rain_status": None},
        {"rainfall_mm": 12.0},
        {"temperature_unit": "F", "temperature_c": 25.0},
        {"schema_version": "2", "temperature_c": 25.0},
        {"source": "unknown", "temperature_c": 25.0},
        {"temperature_c": 25.0, "extra": "no"},
        {"temperature_c": 25.0, "msg_id": "bad"},
    ]
    for patch in bad_payloads:
        payload = {
            "schema_version": "1",
            "msg_id": "msg-env-bad-0001",
            "ts": now.isoformat(),
            "source": "measured",
        }
        payload.update(patch)
        response = client.post(
            f"/api/v1/devices/{device_id}/environment-telemetry",
            headers={"X-Device-Id": device_id, "X-Device-Secret": secret},
            json=payload,
        )
        assert response.status_code == 422, (payload, response.text)
        assert "internal" not in response.text.lower()

    # Non-finite numbers and bad timestamps are rejected.
    for raw_value in ("NaN", "Infinity", "-Infinity"):
        response = client.post(
            f"/api/v1/devices/{device_id}/environment-telemetry",
            headers={
                "X-Device-Id": device_id,
                "X-Device-Secret": secret,
                "Content-Type": "application/json",
            },
            content=(
                '{"schema_version":"1","msg_id":"msg-env-nan-0001",'
                f'"ts":"{now.isoformat()}","source":"measured",'
                f'"temperature_c":{raw_value}}}'
            ),
        )
        assert response.status_code == 422, response.text
    skew = client.post(
        f"/api/v1/devices/{device_id}/environment-telemetry",
        headers={"X-Device-Id": device_id, "X-Device-Secret": secret},
        json={
            "schema_version": "1",
            "msg_id": "msg-env-skew-0001",
            "ts": (now - timedelta(hours=2)).isoformat(),
            "source": "measured",
            "temperature_c": 25.0,
        },
    )
    assert skew.status_code == 422

    # Out-of-range and skew rejections are audited (FR-M05-04).
    from app.models.audit import AuthAuditEvent

    with db_factory() as session:
        event_types = set(
            session.scalars(select(AuthAuditEvent.event_type)).all()
        )
        rows = session.scalars(select(EnvironmentReading)).all()
    assert "environment_reading_rejected" in event_types
    assert len(rows) == 3


def test_ingest_auth_and_replay_rejections_store_nothing(client, seed_users, db_factory):
    admin = _token(client, "adminuser")
    device = _device(client, admin, name="Env Auth Node")
    device_id = device["device_id"]
    secret = device["device_secret"]
    now = datetime.now(timezone.utc)

    missing = client.post(
        f"/api/v1/devices/{device_id}/environment-telemetry",
        json={
            "schema_version": "1",
            "msg_id": "msg-env-auth-0001",
            "ts": now.isoformat(),
            "source": "measured",
            "temperature_c": 25.0,
        },
    )
    assert missing.status_code == 401
    assert missing.json()["error"] == "invalid_device_credentials"
    _telemetry(client, device_id, "wrong-secret-value", "msg-env-auth-0002", expect=401)
    mismatch = client.post(
        f"/api/v1/devices/{device_id}/environment-telemetry",
        headers={"X-Device-Id": "dev-otherdevice01", "X-Device-Secret": secret},
        json={
            "schema_version": "1",
            "msg_id": "msg-env-auth-0003",
            "ts": now.isoformat(),
            "source": "measured",
            "temperature_c": 25.0,
        },
    )
    assert mismatch.status_code == 401
    # A user bearer token cannot write device telemetry.
    bearer = client.post(
        f"/api/v1/devices/{device_id}/environment-telemetry",
        headers=admin,
        json={
            "schema_version": "1",
            "msg_id": "msg-env-auth-0004",
            "ts": now.isoformat(),
            "source": "measured",
            "temperature_c": 25.0,
        },
    )
    assert bearer.status_code == 401
    with db_factory() as session:
        assert session.scalars(select(EnvironmentReading)).all() == []

    _telemetry(client, device_id, secret, "msg-env-replay-0001")
    _telemetry(client, device_id, secret, "msg-env-replay-0001", expect=409)
    with db_factory() as session:
        assert len(session.scalars(select(EnvironmentReading)).all()) == 1

    disabled = client.patch(
        f"/api/v1/devices/{device_id}/status",
        headers=admin,
        json={"status": "inactive", "current_password": PASSWORD},
    )
    assert disabled.status_code == 200, disabled.text
    _telemetry(client, device_id, secret, "msg-env-auth-0005", expect=401)


def test_latest_history_freshness_and_m03_integration(client, seed_users, db_factory):
    admin = _token(client, "adminuser")
    viewer = _token(client, "vieweruser")
    robot_a = _robot(client, admin, name="Env Farm A")
    robot_b = _robot(client, admin, name="Env Farm B")
    device_a = _device(client, admin, name="Env A Node", robot_uid=robot_a["robot_uid"])
    device_b = _device(client, admin, name="Env B Node", robot_uid=robot_b["robot_uid"])
    device_c = _device(client, admin, name="Loose Env Node")
    _assign(client, admin, robot_a["robot_uid"], seed_users["viewer"]["id"])

    _telemetry(
        client,
        device_a["device_id"],
        device_a["device_secret"],
        "msg-env-latest-0001",
        temperature=31.0,
        humidity=55.0,
        rain="rain",
    )
    _telemetry(
        client,
        device_b["device_id"],
        device_b["device_secret"],
        "msg-env-latest-0002",
        temperature=22.0,
        humidity=80.0,
        rain="dry",
    )

    body = client.get("/api/v1/environment/latest", headers=admin).json()
    assert body["total"] == 3
    assert body["stale_timeout_seconds"] == 30
    by_id = {item["device_id"]: item for item in body["items"]}
    item_a = by_id[device_a["device_id"]]
    assert item_a["temperature_c"] == 31.0
    assert item_a["humidity_percent"] == 55.0
    assert item_a["rain_status"] == "rain"
    assert item_a["sensor_available"] is True
    assert item_a["freshness_status"] == "fresh"
    assert item_a["stale"] is False
    assert item_a["associated_robot_uid"] == robot_a["robot_uid"]
    item_c = by_id[device_c["device_id"]]
    assert item_c["freshness_status"] == "no_data"
    assert item_c["sensor_available"] is False
    assert item_c["temperature_c"] is None
    assert item_c["recorded_at"] is None

    viewer_latest = client.get("/api/v1/environment/latest", headers=viewer).json()
    assert [item["device_id"] for item in viewer_latest["items"]] == [
        device_a["device_id"]
    ]
    assert viewer_latest["total"] == 1
    assert device_b["device_id"] not in str(viewer_latest)

    # M03 environment-overview must use real M05 data, not defaults.
    overview = client.get("/api/v1/dashboard/environment-overview", headers=admin)
    assert overview.status_code == 200, overview.text
    overview_body = overview.json()
    assert overview_body["integration"]["module"] == "M05"
    assert overview_body["integration"]["status"] == "available"
    assert overview_body["integration"]["last_updated"] is not None
    assert overview_body["total"] == 3
    overview_by_id = {
        item["device_id"]: item for item in overview_body["latest_readings"]
    }
    assert overview_by_id[device_a["device_id"]]["temperature_c"] == 31.0
    assert overview_by_id[device_a["device_id"]]["rain_status"] == "rain"
    assert overview_by_id[device_a["device_id"]]["freshness_status"] == "fresh"
    assert overview_by_id[device_a["device_id"]]["rainfall_mm"] is None
    assert overview_by_id[device_c["device_id"]]["sensor_available"] is False
    assert overview_by_id[device_c["device_id"]]["recorded_at"] is None
    viewer_overview = client.get(
        "/api/v1/dashboard/environment-overview", headers=viewer
    )
    assert viewer_overview.status_code == 200
    assert [
        item["device_id"] for item in viewer_overview.json()["latest_readings"]
    ] == [device_a["device_id"]]

    summary = client.get("/api/v1/dashboard/summary", headers=admin).json()
    sources = {item["module"]: item for item in summary["data_sources"]}
    assert sources["M05"]["status"] == "available"
    assert sources["M05"]["last_updated"] is not None

    # Stale and disabled states.
    with db_factory() as session:
        for row in session.scalars(select(EnvironmentReading)).all():
            row.received_at = datetime.now(timezone.utc) - timedelta(minutes=5)
        session.commit()
    stale_latest = client.get("/api/v1/environment/latest", headers=admin).json()
    stale_a = {
        item["device_id"]: item for item in stale_latest["items"]
    }[device_a["device_id"]]
    assert stale_a["stale"] is True
    assert stale_a["freshness_status"] == "stale"
    assert stale_a["age_seconds"] >= 300
    stale_overview = client.get(
        "/api/v1/dashboard/environment-overview", headers=admin
    ).json()
    stale_overview_a = {
        item["device_id"]: item for item in stale_overview["latest_readings"]
    }[device_a["device_id"]]
    assert stale_overview_a["stale"] is True
    assert stale_overview_a["freshness_status"] == "stale"

    disabled = client.patch(
        f"/api/v1/devices/{device_a['device_id']}/status",
        headers=admin,
        json={"status": "inactive", "current_password": PASSWORD},
    )
    assert disabled.status_code == 200, disabled.text
    disabled_latest = client.get("/api/v1/environment/latest", headers=admin).json()
    disabled_a = {
        item["device_id"]: item for item in disabled_latest["items"]
    }[device_a["device_id"]]
    assert disabled_a["freshness_status"] == "disabled"
    assert disabled_a["stale"] is False


def test_environment_history_filters_and_pagination(client, seed_users):
    admin = _token(client, "adminuser")
    viewer = _token(client, "vieweruser")
    robot = _robot(client, admin, name="Env History Rover")
    device = _device(
        client, admin, name="Env History Node", robot_uid=robot["robot_uid"]
    )
    _assign(client, admin, robot["robot_uid"], seed_users["viewer"]["id"])
    base = datetime.now(timezone.utc).replace(microsecond=0) - timedelta(seconds=40)
    for index in range(5):
        _telemetry(
            client,
            device["device_id"],
            device["device_secret"],
            f"msg-env-hist-{index:04d}",
            temperature=20.0 + index,
            humidity=70.0 + index,
            rain="rain" if index % 2 else "dry",
            ts=base + timedelta(seconds=index * 10),
        )
    history = client.get(
        f"/api/v1/devices/{device['device_id']}/environment/readings",
        headers=admin,
    )
    assert history.status_code == 200, history.text
    body = history.json()
    assert body["device_id"] == device["device_id"]
    assert body["total"] == 5
    assert body["limit"] == 20 and body["offset"] == 0
    assert [item["temperature_c"] for item in body["items"]] == [
        24.0, 23.0, 22.0, 21.0, 20.0
    ]
    page_one = client.get(
        f"/api/v1/devices/{device['device_id']}/environment/readings?limit=2&offset=0",
        headers=admin,
    ).json()
    page_two = client.get(
        f"/api/v1/devices/{device['device_id']}/environment/readings?limit=2&offset=2",
        headers=admin,
    ).json()
    assert len(page_one["items"]) == 2 and len(page_two["items"]) == 2
    assert {i["message_id"] for i in page_one["items"]}.isdisjoint(
        {i["message_id"] for i in page_two["items"]}
    )
    range_from = (base + timedelta(seconds=10)).isoformat()
    range_to = (base + timedelta(seconds=30)).isoformat()
    ranged = client.get(
        f"/api/v1/devices/{device['device_id']}/environment/readings",
        headers=admin,
        params={"from": range_from, "to": range_to},
    )
    assert ranged.status_code == 200
    assert ranged.json()["total"] == 3
    assert [item["temperature_c"] for item in ranged.json()["items"]] == [
        23.0, 22.0, 21.0
    ]
    viewer_history = client.get(
        f"/api/v1/devices/{device['device_id']}/environment/readings",
        headers=viewer,
    )
    assert viewer_history.status_code == 200
    assert viewer_history.json()["total"] == 5
    assert (
        client.get(
            "/api/v1/devices/dev-doesnotexist01/environment/readings",
            headers=admin,
        ).status_code
        == 404
    )
    for params in (
        {"from": range_to, "to": range_from},
        {"from": "not-a-date"},
        {"limit": 0},
        {"limit": 101},
        {"offset": -1},
    ):
        response = client.get(
            f"/api/v1/devices/{device['device_id']}/environment/readings",
            headers=admin,
            params=params,
        )
        assert response.status_code == 422, (params, response.text)


def test_environment_thresholds(client, seed_users, db_factory):
    admin = _token(client, "adminuser")
    operator = _token(client, "operatoruser")
    viewer = _token(client, "vieweruser")
    robot = _robot(client, admin, name="Env Threshold Rover")
    device = _device(
        client, admin, name="Env Threshold Node", robot_uid=robot["robot_uid"]
    )
    _assign(client, admin, robot["robot_uid"], seed_users["viewer"]["id"])
    device_id = device["device_id"]

    initial = client.get(
        f"/api/v1/devices/{device_id}/environment/thresholds", headers=viewer
    )
    assert initial.status_code == 200, initial.text
    assert initial.json()["configured"] is False
    assert initial.json()["temperature_min_c"] is None

    updated = client.put(
        f"/api/v1/devices/{device_id}/environment/thresholds",
        headers=admin,
        json={
            "temperature_min_c": 10,
            "temperature_max_c": 35,
            "humidity_min_percent": 40,
            "humidity_max_percent": 80,
            "current_password": PASSWORD,
        },
    )
    assert updated.status_code == 200, updated.text
    assert updated.json()["configured"] is True
    assert updated.json()["temperature_min_c"] == 10
    assert updated.json()["updated_at"] is not None

    partial = client.put(
        f"/api/v1/devices/{device_id}/environment/thresholds",
        headers=admin,
        json={"humidity_min_percent": 45, "current_password": PASSWORD},
    )
    assert partial.status_code == 200
    assert partial.json()["humidity_min_percent"] == 45
    assert partial.json()["temperature_min_c"] == 10
    assert partial.json()["humidity_max_percent"] == 80

    for payload in (
        {"temperature_min_c": 40, "temperature_max_c": 30, "current_password": PASSWORD},
        {"humidity_min_percent": 90, "humidity_max_percent": 80, "current_password": PASSWORD},
        {"temperature_min_c": -41, "current_password": PASSWORD},
        {"humidity_max_percent": 101, "current_password": PASSWORD},
    ):
        inverted = client.put(
            f"/api/v1/devices/{device_id}/environment/thresholds",
            headers=admin,
            json=payload,
        )
        assert inverted.status_code == 422, (payload, inverted.text)
    check = client.get(
        f"/api/v1/devices/{device_id}/environment/thresholds", headers=admin
    ).json()
    assert check["temperature_min_c"] == 10
    assert check["humidity_min_percent"] == 45

    missing_reauth = client.put(
        f"/api/v1/devices/{device_id}/environment/thresholds",
        headers=admin,
        json={"temperature_min_c": 12},
    )
    assert missing_reauth.status_code == 422
    wrong_reauth = client.put(
        f"/api/v1/devices/{device_id}/environment/thresholds",
        headers=admin,
        json={"temperature_min_c": 12, "current_password": "WrongPass!2026"},
    )
    assert wrong_reauth.status_code == 403
    assert wrong_reauth.json()["error"] == "reauthentication_failed"
    for headers in (operator, viewer):
        denied = client.put(
            f"/api/v1/devices/{device_id}/environment/thresholds",
            headers=headers,
            json={"temperature_min_c": 12, "current_password": PASSWORD},
        )
        assert denied.status_code == 403
    assert (
        client.get(
            "/api/v1/devices/dev-doesnotexist01/environment/thresholds",
            headers=admin,
        ).status_code
        == 404
    )

    from app.models.audit import AuthAuditEvent

    with db_factory() as session:
        event_types = set(
            session.scalars(select(AuthAuditEvent.event_type)).all()
        )
    assert "environment_device_thresholds_updated" in event_types
