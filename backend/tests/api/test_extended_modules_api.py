"""API smoke tests for M08-M10 and M12-M22."""

from datetime import datetime, timezone

from tests.conftest import PASSWORD, auth_headers, login


def _token(client, username):
    response = login(client, username)
    assert response.status_code == 200, response.text
    return auth_headers(response.json()["access_token"])


def _device(client, admin):
    robot = client.post(
        "/api/v1/robots",
        headers=admin,
        json={"name": "Extended Module Rover", "current_password": PASSWORD},
    )
    assert robot.status_code == 201, robot.text
    device = client.post(
        "/api/v1/devices",
        headers=admin,
        json={
            "name": "Extended Module Device",
            "robot_uid": robot.json()["robot_uid"],
            "current_password": PASSWORD,
        },
    )
    assert device.status_code == 201, device.text
    return device.json()


def test_integration_status_and_self_test(client, seed_users):
    admin = _token(client, "adminuser")
    status = client.get("/api/v1/integration/status", headers=admin)
    assert status.status_code == 200, status.text
    assert status.json()["checks"]["database"] == "available"

    test = client.post("/api/v1/integration/self-test", headers=admin)
    assert test.status_code == 200, test.text
    assert test.json()["passed"] is True


def test_alert_fault_notification_and_reporting(client, seed_users):
    admin = _token(client, "adminuser")
    alert = client.post(
        "/api/v1/alerts",
        headers=admin,
        json={"module": "M17", "category": "battery", "severity": "critical", "message": "Battery fault"},
    )
    assert alert.status_code == 200, alert.text

    ack = client.patch(
        f"/api/v1/alerts/{alert.json()['id']}",
        headers=admin,
        json={"status": "acknowledged"},
    )
    assert ack.status_code == 200, ack.text
    assert ack.json()["status"] == "acknowledged"

    fault = client.post(
        "/api/v1/safety/faults",
        headers=admin,
        json={"fault_type": "battery_low", "severity": "critical", "description": "Battery below threshold"},
    )
    assert fault.status_code == 200, fault.text

    report = client.post(
        "/api/v1/reports",
        headers=admin,
        json={"report_type": "farm-summary", "format": "json"},
    )
    assert report.status_code == 200, report.text
    assert report.json()["status"] == "completed"


def test_water_power_irrigation_and_ai_routes(client, seed_users):
    admin = _token(client, "adminuser")
    device = _device(client, admin)
    public_id = device["device_id"]
    now = datetime.now(timezone.utc).isoformat()

    heartbeat = client.post(
        f"/api/v1/devices/{public_id}/heartbeat",
        headers={
            "X-Device-Id": public_id,
            "X-Device-Secret": device["device_secret"],
        },
        json={"message_id": "heartbeat-irrigation-001"},
    )
    assert heartbeat.status_code == 200, heartbeat.text

    tank = client.post(
        f"/api/v1/water/devices/{public_id}/tank-readings",
        headers=admin,
        json={
            "message_id": "tank-001",
            "recorded_at": now,
            "tank_level_percent": 72.5,
            "water_liters": 725,
            "tank_capacity_liters": 1000,
        },
    )
    assert tank.status_code == 200, tank.text

    power = client.post(
        f"/api/v1/power/devices/{public_id}/readings",
        headers=admin,
        json={
            "message_id": "power-001",
            "recorded_at": now,
            "battery_percent": 91,
            "battery_voltage": 12.6,
            "solar_charging": True,
        },
    )
    assert power.status_code == 200, power.text

    irrigation = client.post(
        f"/api/v1/irrigation/devices/{public_id}/events",
        headers=admin,
        json={"action": "start", "mode": "manual", "duration_seconds": 60},
    )
    assert irrigation.status_code == 200, irrigation.text

    inference = client.post(
        "/api/v1/ai/inferences",
        headers=admin,
        json={
            "task_type": "advisory",
            "confidence": 0.82,
            "prediction_label": "Normal",
            "risk_level": "low",
            "result": {"message": "Continue monitoring"},
        },
    )
    assert inference.status_code == 200, inference.text


def test_alert_rule_crud_and_analytics_rebuild(client, seed_users):
    admin = _token(client, "adminuser")

    rule = client.post(
        "/api/v1/alerts/rules",
        headers=admin,
        json={
            "name": "Low battery warning",
            "module": "M10",
            "metric": "battery_percent",
            "operator": "<",
            "threshold_value": 20,
            "severity": "warning",
            "cooldown_seconds": 300,
            "enabled": True,
        },
    )
    assert rule.status_code == 200, rule.text

    updated = client.patch(
        f"/api/v1/alerts/rules/{rule.json()['id']}",
        headers=admin,
        json={
            "name": "Low battery warning",
            "module": "M10",
            "metric": "battery_percent",
            "operator": "<=",
            "threshold_value": 15,
            "severity": "critical",
            "cooldown_seconds": 600,
            "enabled": False,
        },
    )
    assert updated.status_code == 200, updated.text
    assert updated.json()["enabled"] is False

    deleted = client.delete(
        f"/api/v1/alerts/rules/{rule.json()['id']}",
        headers=admin,
    )
    assert deleted.status_code == 200, deleted.text

    rebuild = client.post(
        "/api/v1/analytics/aggregates/rebuild",
        headers=admin,
    )
    assert rebuild.status_code == 200, rebuild.text
    assert rebuild.json()["rebuilt"] is True


def test_extended_mutations_and_reads_are_user_scoped(client, seed_users):
    admin = _token(client, "adminuser")
    operator = _token(client, "operatoruser")

    admin_alert = client.post(
        "/api/v1/alerts",
        headers=admin,
        json={
            "module": "M17",
            "category": "device",
            "severity": "critical",
            "message": "Admin-only alert",
        },
    )
    assert admin_alert.status_code == 200, admin_alert.text

    spoofed = client.post(
        "/api/v1/safety/faults",
        headers=operator,
        json={
            "fault_type": "unauthorized_target",
            "severity": "critical",
            "description": "Should be rejected",
            "robot_id": 999,
        },
    )
    assert spoofed.status_code == 404

    operator_report = client.post(
        "/api/v1/reports",
        headers=operator,
        json={"report_type": "operator-summary", "format": "json"},
    )
    assert operator_report.status_code == 200, operator_report.text

    reports = client.get("/api/v1/reports", headers=operator)
    assert reports.status_code == 200, reports.text
    assert {item["report_uid"] for item in reports.json()["items"]} == {
        operator_report.json()["report_uid"]
    }

    operator_alerts = client.get("/api/v1/alerts", headers=operator)
    assert operator_alerts.status_code == 200, operator_alerts.text


def test_irrigation_offline_and_duplicate_interlocks(client, seed_users):
    admin = _token(client, "adminuser")
    device = _device(client, admin)

    offline = client.post(
        f"/api/v1/irrigation/devices/{device['device_id']}/events",
        headers=admin,
        json={"action": "start", "mode": "manual", "duration_seconds": 60},
    )
    assert offline.status_code == 409
    assert offline.json()["error"] in ("device_offline", "stale_water_reading")

    heartbeat = client.post(
        f"/api/v1/devices/{device['device_id']}/heartbeat",
        headers={
            "X-Device-Id": device["device_id"],
            "X-Device-Secret": device["device_secret"],
        },
        json={"message_id": "heartbeat-irrigation-interlock"},
    )
    assert heartbeat.status_code == 200, heartbeat.text

    started = client.post(
        f"/api/v1/irrigation/devices/{device['device_id']}/events",
        headers=admin,
        json={"action": "start", "mode": "manual", "duration_seconds": 60},
    )
    assert started.status_code == 200, started.text

    duplicate = client.post(
        f"/api/v1/irrigation/devices/{device['device_id']}/events",
        headers=admin,
        json={"action": "start", "mode": "manual", "duration_seconds": 60},
    )
    assert duplicate.status_code == 409
    assert duplicate.json()["error"] == "duplicate_irrigation_request"

    invalid_schedule = client.post(
        f"/api/v1/irrigation/devices/{device['device_id']}/schedules",
        headers=admin,
        json={
            "name": "Invalid schedule",
            "start_time_utc": "25:99",
            "days_of_week": "mon,mon",
            "duration_seconds": 600,
        },
    )
    assert invalid_schedule.status_code == 422
