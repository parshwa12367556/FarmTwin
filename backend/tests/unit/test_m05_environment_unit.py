"""Unit tests for M05: schemas, models, repository and service logic."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

import pytest
from pydantic import ValidationError

from app.core.exceptions import AppError
from app.models.device import Device, RobotDeviceAssociation
from app.models.environment import (
    ENVIRONMENT_SCHEMA_VERSION,
    ENVIRONMENT_SOURCES,
    EnvironmentReading,
)
from app.models.robot import Robot
from app.repositories import environment_repo
from app.schemas.environment import (
    EnvironmentTelemetryRequest,
    EnvironmentThresholdUpdateRequest,
)
from app.services import environment_service


def _payload(**overrides):
    payload = {
        "schema_version": "1",
        "msg_id": "msg-env-unit-0001",
        "ts": datetime.now(timezone.utc).isoformat(),
        "source": "measured",
        "temperature_c": 26.5,
        "humidity_percent": 62.0,
        "rain_status": "dry",
    }
    payload.update(overrides)
    return payload


def test_environment_schemas_validate_input():
    valid = EnvironmentTelemetryRequest(**_payload())
    assert valid.temperature_c == 26.5
    assert valid.rain_status == "dry"
    only_rain = EnvironmentTelemetryRequest(
        **_payload(temperature_c=None, humidity_percent=None, rain_status="rain")
    )
    assert only_rain.temperature_c is None

    invalid = [
        _payload(schema_version="2"),
        _payload(msg_id="short"),
        _payload(source="unknown"),
        _payload(rain_status="storm"),
        _payload(temperature_c=None, humidity_percent=None, rain_status=None),
        _payload(extra="unexpected"),
        _payload(rainfall_mm=5.0),
        _payload(temperature_unit="F"),
    ]
    for payload in invalid:
        with pytest.raises(ValidationError):
            EnvironmentTelemetryRequest(**payload)

    thresholds = EnvironmentThresholdUpdateRequest(
        temperature_min_c=-10,
        temperature_max_c=40,
        humidity_min_percent=20,
        humidity_max_percent=90,
        current_password="x",
    )
    assert thresholds.temperature_max_c == 40
    for bad in (
        {"temperature_min_c": 40, "temperature_max_c": 30, "current_password": "x"},
        {"humidity_min_percent": 90, "humidity_max_percent": 80, "current_password": "x"},
        {"temperature_min_c": -41, "current_password": "x"},
        {"temperature_max_c": 81, "current_password": "x"},
        {"humidity_max_percent": 101, "current_password": "x"},
        {"temperature_min_c": 20},
    ):
        with pytest.raises(ValidationError):
            EnvironmentThresholdUpdateRequest(**bad)


def test_environment_reference_constants():
    assert ENVIRONMENT_SCHEMA_VERSION == "1"
    assert set(ENVIRONMENT_SOURCES) == {"measured", "simulated"}


def test_repository_readings_latest_history_and_scope(db):
    robot_a = Robot(robot_uid="rb-env-unit-a", name="Env Unit A")
    robot_b = Robot(robot_uid="rb-env-unit-b", name="Env Unit B")
    device_a = Device(device_id="dev-env-unit-a", name="Env A")
    device_b = Device(device_id="dev-env-unit-b", name="Env B")
    device_c = Device(device_id="dev-env-unit-c", name="Env C")
    db.add_all([robot_a, robot_b, device_a, device_b, device_c])
    db.flush()
    db.add(RobotDeviceAssociation(robot_id=robot_a.id, device_id=device_a.id))
    db.add(RobotDeviceAssociation(robot_id=robot_b.id, device_id=device_b.id))
    now = datetime.now(timezone.utc)
    for index in range(3):
        db.add(
            EnvironmentReading(
                device_id=device_a.id,
                message_id=f"msg-env-unit-rep-{index:04d}",
                schema_version="1",
                recorded_at=now + timedelta(seconds=index),
                received_at=now + timedelta(seconds=index),
                source="measured",
                temperature_c=20.0 + index,
                humidity_percent=60.0,
                rain_status="dry",
            )
        )
    db.add(
        EnvironmentReading(
            device_id=device_b.id,
            message_id="msg-env-unit-b-0001",
            schema_version="1",
            recorded_at=now,
            received_at=now + timedelta(seconds=10),
            source="measured",
            temperature_c=30.0,
        )
    )
    db.commit()

    latest = environment_repo.latest_readings_by_device(db, [device_a.id])
    assert latest[device_a.id].temperature_c == 22.0
    assert environment_repo.latest_readings_by_device(db, []) == {}
    page, total = environment_repo.list_device_readings(
        db, device_a.id, limit=2, offset=0
    )
    assert total == 3
    assert [item.message_id for item in page] == [
        "msg-env-unit-rep-0002",
        "msg-env-unit-rep-0001",
    ]
    ranged, ranged_total = environment_repo.list_device_readings(
        db,
        device_a.id,
        limit=10,
        offset=0,
        recorded_from=now + timedelta(seconds=1),
        recorded_to=now + timedelta(seconds=2),
    )
    assert ranged_total == 2
    assert [item.temperature_c for item in ranged] == [22.0, 21.0]

    scoped, scoped_total = environment_repo.list_devices_for_latest(
        db, allowed_robot_ids={robot_a.id}, limit=100, offset=0
    )
    assert scoped_total == 1
    assert [item.device_id for item in scoped] == ["dev-env-unit-a"]
    all_devices, all_total = environment_repo.list_devices_for_latest(
        db, allowed_robot_ids=None, limit=100, offset=0
    )
    assert all_total == 3
    assert {item.device_id for item in all_devices} == {
        "dev-env-unit-a",
        "dev-env-unit-b",
        "dev-env-unit-c",
    }
    assert environment_repo.list_devices_for_latest(
        db, allowed_robot_ids=set(), limit=100, offset=0
    ) == ([], 0)
    from app.database.base import ensure_utc

    assert ensure_utc(
        environment_repo.latest_received_at(db, allowed_robot_ids={robot_a.id})
    ) == now + timedelta(seconds=2)
    assert ensure_utc(
        environment_repo.latest_received_at(db, allowed_robot_ids={robot_b.id})
    ) == now + timedelta(seconds=10)
    assert environment_repo.latest_received_at(
        db, allowed_robot_ids=set()
    ) is None
    assert environment_repo.get_device_threshold(db, device_a.id) is None


def test_service_freshness_and_threshold_validation():
    now = datetime.now(timezone.utc)
    active = Device(device_id="dev-env-fresh", name="Env Fresh", status="active")
    inactive = Device(device_id="dev-env-off", name="Env Off", status="inactive")
    reading = EnvironmentReading(
        device_id=1,
        message_id="msg-env-fresh-0001",
        schema_version="1",
        recorded_at=now,
        received_at=now,
        source="measured",
        temperature_c=25.0,
    )
    assert environment_service.freshness_for(
        active, None, now=now, stale_timeout_seconds=30
    ) == (None, "no_data")
    assert environment_service.freshness_for(
        active, reading, now=now + timedelta(seconds=10), stale_timeout_seconds=30
    ) == (10, "fresh")
    assert environment_service.freshness_for(
        active, reading, now=now + timedelta(seconds=31), stale_timeout_seconds=30
    ) == (31, "stale")
    age, status = environment_service.freshness_for(
        inactive, reading, now=now + timedelta(seconds=5), stale_timeout_seconds=30
    )
    assert status == "disabled" and age == 5
    assert environment_service.freshness_for(
        inactive, None, now=now, stale_timeout_seconds=30
    ) == (None, "disabled")

    with pytest.raises(AppError) as exc:
        environment_service._validate_bounds(40.0, 30.0, None, None)
    assert exc.value.status_code == 422
    with pytest.raises(AppError) as exc:
        environment_service._validate_bounds(None, None, 90.0, 80.0)
    assert exc.value.status_code == 422
    environment_service._validate_bounds(-10.0, 40.0, 20.0, 80.0)
