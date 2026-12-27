"""M12 MQTT transport unit tests using mocks; no broker or hardware is assumed."""

from __future__ import annotations

from datetime import datetime, timezone

import pytest
from sqlalchemy import select

from app.core.config import get_settings
from app.services.mqtt_service import (
    command_ack_topic,
    command_topic,
    heartbeat_topic,
    status_topic,
    telemetry_topic,
)


def test_mqtt_topic_generation_is_device_isolated():
    assert telemetry_topic("dev-test-0001") == "farmtwin/v1/devices/dev-test-0001/telemetry"
    assert command_topic("dev-test-0001") == "farmtwin/v1/devices/dev-test-0001/commands"
    assert command_ack_topic("dev-test-0001") == "farmtwin/v1/devices/dev-test-0001/command-ack"
    assert heartbeat_topic("dev-test-0001") == "farmtwin/v1/devices/dev-test-0001/heartbeat"
    assert status_topic("dev-test-0001") == "farmtwin/v1/devices/dev-test-0001/status"

    for invalid in ("", "../dev", "dev/one", "device one"):
        with pytest.raises(ValueError):
            telemetry_topic(invalid)


def test_mqtt_configuration_defaults_are_safe_and_disabled():
    settings = get_settings()
    assert settings.mqtt_enabled is False
    assert settings.mqtt_qos in (0, 1, 2)
    assert settings.mqtt_reconnect_delay_seconds >= 1


def test_mock_dispatch_reports_broker_publish_without_physical_hardware():
    from app.services.mqtt_service import MQTTService

    settings = get_settings().model_copy(update={"mqtt_enabled": True})
    service = MQTTService(settings)
    service._connected = True

    class FakeInfo:
        rc = 0
        def wait_for_publish(self, timeout):
            return None

        def is_published(self):
            return True

    class FakeClient:
        def publish(self, topic, payload, qos, retain):
            assert topic == "farmtwin/v1/devices/dev-test-0001/commands"
            assert b'"command_id"' in payload
            return FakeInfo()

    service._client = FakeClient()
    result = service.dispatch({
        "command_id": "cmd-test-0001",
        "device_id": "dev-test-0001",
        "action": "stop",
        "issued_at": datetime.now(timezone.utc),
        "expires_at": datetime.now(timezone.utc),
    })
    assert result.delivered is True
    assert result.transport == "mqtt"
    assert result.status == "dispatched"


def test_mqtt_telemetry_routing_persists_soil_reading(db):
    from app.models.device import Device
    from app.services.mqtt_service import MQTTService

    device = Device(
        device_id="dev-mqtt-soil-0001",
        name="MQTT Soil Device",
        device_type="rover",
        status="active",
    )
    db.add(device)
    db.commit()

    service = MQTTService(get_settings())
    service._process_telemetry(
        db,
        device,
        {
            "schema_version": "1",
            "msg_id": "mqtt-soil-0001",
            "ts": "2026-12-27T09:30:00Z",
            "readings": {
                "soil_moisture": 42.5,
                "soil_ph": 6.7,
            },
        },
    )
    db.commit()

    from app.models.soil import SoilReading
    reading = db.scalars(
        select(SoilReading).where(
            SoilReading.device_id == device.id
        )
    ).first()
    assert reading is not None
    assert reading.soil_moisture_raw == 42.5
    assert reading.soil_ph_raw == 6.7

