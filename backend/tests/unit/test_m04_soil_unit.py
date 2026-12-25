"""Unit tests for M04 Soil Monitoring: schemas, models, repository and service."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

import pytest
from pydantic import ValidationError

from app.models.device import Device, RobotDeviceAssociation
from app.models.robot import Robot
from app.models.soil import (
    CROP_PROFILES,
    SOIL_SCHEMA_VERSION,
    SOIL_SOURCES,
    SoilCalibration,
    SoilReading,
)
from app.repositories import soil_repo
from app.schemas.soil import (
    SoilCalibrationRequest,
    SoilTelemetryRequest,
    SoilThresholdUpdateRequest,
)
from app.services import soil_service


def _telemetry_payload(**overrides):
    payload = {
        "schema_version": "1",
        "msg_id": "msg-unit-0001",
        "ts": datetime.now(timezone.utc).isoformat(),
        "source": "measured",
        "soil_moisture_percent": 42.5,
        "soil_ph": 6.8,
    }
    payload.update(overrides)
    return payload


def test_soil_schemas_validate_input():
    valid = SoilTelemetryRequest(**_telemetry_payload())
    assert valid.soil_moisture_percent == 42.5
    assert valid.soil_ph == 6.8
    only_ph = SoilTelemetryRequest(**_telemetry_payload(soil_moisture_percent=None))
    assert only_ph.soil_moisture_percent is None

    invalid_payloads = [
        _telemetry_payload(schema_version="2"),
        _telemetry_payload(msg_id="short"),
        _telemetry_payload(msg_id="bad id!"),
        _telemetry_payload(soil_moisture_percent=101.0),
        _telemetry_payload(soil_moisture_percent=-1.0),
        _telemetry_payload(soil_ph=14.1),
        _telemetry_payload(soil_moisture_percent=None, soil_ph=None),
        _telemetry_payload(source="unknown"),
        _telemetry_payload(extra="unexpected"),
    ]
    for payload in invalid_payloads:
        with pytest.raises(ValidationError):
            SoilTelemetryRequest(**payload)

    thresholds = SoilThresholdUpdateRequest(
        moisture_min_percent=20,
        moisture_max_percent=60,
        ph_min=5,
        ph_max=8,
        current_password="x",
    )
    assert thresholds.ph_max == 8
    for bad in (
        {"moisture_min_percent": 70, "moisture_max_percent": 60, "current_password": "x"},
        {"ph_min": 9, "ph_max": 7, "current_password": "x"},
        {"moisture_max_percent": 101, "current_password": "x"},
        {"ph_min": -1, "current_password": "x"},
        {"moisture_min_percent": 20},
    ):
        with pytest.raises(ValidationError):
            SoilThresholdUpdateRequest(**bad)

    calibration = SoilCalibrationRequest(
        moisture_slope=1.1,
        moisture_offset=-2.0,
        ph_slope=0.9,
        ph_offset=0.5,
        calibrated_at=datetime.now(timezone.utc).isoformat(),
        current_password="x",
    )
    assert calibration.moisture_slope == 1.1
    with pytest.raises(ValidationError):
        SoilCalibrationRequest(
            moisture_slope=0,
            moisture_offset=0,
            ph_slope=1,
            ph_offset=0,
            calibrated_at=datetime.now(timezone.utc).isoformat(),
            current_password="x",
        )


def test_crop_profiles_reference_data_and_seeding(db):
    expected = [
        ("CR-SC", "Sugarcane"),
        ("CR-PD", "Paddy (Rice)"),
        ("CR-GN", "Groundnut"),
        ("CR-TU", "Turmeric"),
        ("CR-CH", "Chilli"),
        ("CR-JW", "Jowar"),
        ("CR-TB", "Tobacco"),
    ]
    assert SOIL_SCHEMA_VERSION == "1"
    assert set(SOIL_SOURCES) == {"measured", "simulated"}
    assert list(CROP_PROFILES) == expected

    soil_service.ensure_crop_profiles(db)
    db.commit()
    rows = soil_repo.list_crop_profiles(db)
    assert [(row.crop_code, row.crop_name) for row in rows] == expected
    # Profiles are reference data; no threshold value is invented.
    assert all(
        row.moisture_min_percent is None
        and row.moisture_max_percent is None
        and row.ph_min is None
        and row.ph_max is None
        for row in rows
    )
    assert soil_repo.get_crop_profile(db, "CR-SC").crop_name == "Sugarcane"
    assert soil_repo.get_crop_profile(db, "CR-XX") is None


def test_repository_readings_latest_history_and_calibration(db):
    device = Device(device_id="dev-unit-repo", name="Unit Repo Node")
    db.add(device)
    db.flush()
    now = datetime.now(timezone.utc)

    earlier_calibration = SoilCalibration(
        device_id=device.id,
        calibrated_at=now - timedelta(minutes=10),
        moisture_slope=1.0,
    )
    later_calibration = SoilCalibration(
        device_id=device.id,
        calibrated_at=now,
        moisture_slope=1.2,
    )
    db.add_all([earlier_calibration, later_calibration])
    for index in range(3):
        db.add(
            SoilReading(
                device_id=device.id,
                message_id=f"msg-unit-rep-{index:04d}",
                schema_version="1",
                recorded_at=now + timedelta(seconds=index),
                received_at=now + timedelta(seconds=index),
                source="measured",
                soil_moisture_raw=10.0 + index,
                soil_ph_raw=6.5,
            )
        )
    db.commit()

    latest = soil_repo.latest_readings_by_device(db, [device.id])
    assert latest[device.id].soil_moisture_raw == 12.0
    assert soil_repo.latest_readings_by_device(db, []) == {}

    page, total = soil_repo.list_device_readings(db, device.id, limit=2, offset=0)
    assert total == 3
    assert [item.message_id for item in page] == [
        "msg-unit-rep-0002",
        "msg-unit-rep-0001",
    ]
    ranged, ranged_total = soil_repo.list_device_readings(
        db,
        device.id,
        limit=10,
        offset=0,
        recorded_from=now + timedelta(seconds=1),
        recorded_to=now + timedelta(seconds=2),
    )
    assert ranged_total == 2
    assert [item.soil_moisture_raw for item in ranged] == [12.0, 11.0]

    calibration = soil_repo.get_latest_calibration(db, device.id)
    assert calibration is not None
    assert calibration.calibrated_at == now
    assert calibration.moisture_slope == 1.2


def test_repository_scope_queries(db):
    robot_a = Robot(robot_uid="rb-unit-soil-a", name="Unit Soil Rover A")
    robot_b = Robot(robot_uid="rb-unit-soil-b", name="Unit Soil Rover B")
    device_a = Device(device_id="dev-unit-scope-a", name="Unit Scope A")
    device_b = Device(device_id="dev-unit-scope-b", name="Unit Scope B")
    device_c = Device(device_id="dev-unit-scope-c", name="Unit Scope C")
    db.add_all([robot_a, robot_b, device_a, device_b, device_c])
    db.flush()
    db.add(RobotDeviceAssociation(robot_id=robot_a.id, device_id=device_a.id))
    db.add(RobotDeviceAssociation(robot_id=robot_b.id, device_id=device_b.id))
    now = datetime.now(timezone.utc)
    db.add(
        SoilReading(
            device_id=device_a.id,
            message_id="msg-unit-scope-a",
            schema_version="1",
            recorded_at=now,
            received_at=now,
            source="measured",
            soil_moisture_raw=40.0,
        )
    )
    db.add(
        SoilReading(
            device_id=device_b.id,
            message_id="msg-unit-scope-b",
            schema_version="1",
            recorded_at=now,
            received_at=now + timedelta(seconds=10),
            source="measured",
            soil_moisture_raw=45.0,
        )
    )
    db.commit()

    scoped, scoped_total = soil_repo.list_devices_for_latest(
        db, allowed_robot_ids={robot_a.id}, limit=100, offset=0
    )
    assert scoped_total == 1
    assert [item.device_id for item in scoped] == ["dev-unit-scope-a"]

    all_devices, all_total = soil_repo.list_devices_for_latest(
        db, allowed_robot_ids=None, limit=100, offset=0
    )
    assert all_total == 3
    assert {item.device_id for item in all_devices} == {
        "dev-unit-scope-a",
        "dev-unit-scope-b",
        "dev-unit-scope-c",
    }
    assert soil_repo.list_devices_for_latest(
        db, allowed_robot_ids=set(), limit=100, offset=0
    ) == ([], 0)

    from app.database.base import ensure_utc

    assert ensure_utc(
        soil_repo.latest_received_at(db, allowed_robot_ids={robot_a.id})
    ) == now
    assert ensure_utc(
        soil_repo.latest_received_at(db, allowed_robot_ids={robot_b.id})
    ) == now + timedelta(seconds=10)
    assert soil_repo.latest_received_at(db, allowed_robot_ids=set()) is None


def test_service_freshness_and_calibration_clamping():
    now = datetime.now(timezone.utc)
    active = Device(device_id="dev-unit-fresh", name="Unit Fresh", status="active")
    inactive = Device(device_id="dev-unit-off", name="Unit Off", status="inactive")
    reading = SoilReading(
        device_id=1,
        message_id="msg-unit-fresh-0001",
        schema_version="1",
        recorded_at=now,
        received_at=now,
        source="measured",
        soil_moisture_raw=40.0,
    )

    assert soil_service.freshness_for(
        active, None, now=now, stale_timeout_seconds=30
    ) == (None, "no_data")
    age, status = soil_service.freshness_for(
        active, reading, now=now + timedelta(seconds=5), stale_timeout_seconds=30
    )
    assert status == "fresh"
    assert age == 5
    age, status = soil_service.freshness_for(
        active, reading, now=now + timedelta(seconds=31), stale_timeout_seconds=30
    )
    assert status == "stale"
    assert age == 31
    age, status = soil_service.freshness_for(
        inactive, reading, now=now + timedelta(seconds=5), stale_timeout_seconds=30
    )
    assert status == "disabled"
    assert age == 5
    assert soil_service.freshness_for(
        inactive, None, now=now, stale_timeout_seconds=30
    ) == (None, "disabled")

    assert (
        soil_service._apply_calibration(
            None, slope=1.0, offset=0.0, low=0.0, high=100.0
        )
        is None
    )
    assert soil_service._apply_calibration(
        120.0, slope=1.0, offset=0.0, low=0.0, high=100.0
    ) == 100.0
    assert soil_service._apply_calibration(
        50.0, slope=1.1, offset=-2.0, low=0.0, high=100.0
    ) == 53.0
    assert soil_service._apply_calibration(
        -5.0, slope=1.0, offset=0.0, low=0.0, high=14.0
    ) == 0.0
