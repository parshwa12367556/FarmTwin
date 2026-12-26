"""Data integrity tests for the overall FarmTwin schema (M08–M22 + backup_records)."""

from __future__ import annotations

import os
import sqlite3
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

import pytest
from sqlalchemy.exc import IntegrityError

from app.models.ai import AiInferenceResult, AiModelRegistry, AiUploadedImage
from app.models.alerts import Alert, Notification, SafetyFault
from app.models.analytics import ReportJob, RetentionPolicy, SystemSetting, TelemetryAggregate
from app.models.backup import BackupRecord
from app.models.device import Device
from app.models.digital_twin import DigitalTwinSnapshot, DigitalTwinState
from app.models.iot import IotBrokerStatus, IotMessage
from app.models.irrigation import IrrigationEvent, IrrigationSchedule, IrrigationSetting
from app.models.power import PowerReading
from app.models.robot import Robot
from app.models.user import User
from app.models.water import WaterFlowReading, WaterTankReading

BACKEND_DIR = Path(__file__).resolve().parents[2]

NEW_TABLES = {
    "irrigation_events",
    "irrigation_schedules",
    "irrigation_settings",
    "water_tank_readings",
    "water_flow_readings",
    "water_thresholds",
    "power_readings",
    "power_thresholds",
    "digital_twin_states",
    "digital_twin_snapshots",
    "iot_messages",
    "iot_broker_status",
    "alerts",
    "alert_rules",
    "notifications",
    "safety_faults",
    "telemetry_aggregates",
    "retention_policies",
    "report_jobs",
    "system_settings",
    "user_settings",
    "ai_model_registry",
    "ai_uploaded_images",
    "ai_inference_results",
    "ai_advisories",
    "backup_records",
}


def _run_alembic(database_url: str, *args: str) -> subprocess.CompletedProcess:
    env = os.environ.copy()
    env["FT_SECRET_KEY"] = "overall-schema-secret-key-0123456789abcdef"
    env["FT_DATABASE_URL"] = database_url
    return subprocess.run(
        [sys.executable, "-m", "alembic", *args],
        cwd=BACKEND_DIR,
        env=env,
        capture_output=True,
        text=True,
        timeout=60,
    )


def _tables(db_file: Path) -> set[str]:
    conn = sqlite3.connect(db_file)
    try:
        return {
            row[0]
            for row in conn.execute(
                "select name from sqlite_master where type='table' and name not like 'sqlite_%'"
            ).fetchall()
        }
    finally:
        conn.close()


def test_overall_schema_migration_cycle_and_seeds(tmp_path):
    db_file = tmp_path / "overall.db"
    url = f"sqlite:///{db_file.as_posix()}"

    up = _run_alembic(url, "upgrade", "head")
    assert up.returncode == 0, up.stderr
    tables = _tables(db_file)
    assert len(tables) == 57
    assert NEW_TABLES <= tables

    conn = sqlite3.connect(db_file)
    try:
        assert conn.execute("select version_num from alembic_version").fetchone()[0] == "a8b4c2d9e1f3"
        assert conn.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
        assert conn.execute("PRAGMA foreign_key_check").fetchall() == []
        # Verify seeded defaults are safe and honest.
        broker = conn.execute("select broker_name, status from iot_broker_status").fetchall()
        assert broker == [("default_mqtt", "not_integrated")]
        auto_delete_on = conn.execute(
            "select count(*) from retention_policies where auto_delete_enabled != 0"
        ).fetchone()[0]
        assert auto_delete_on == 0
        assert conn.execute("select count(*) from retention_policies").fetchone()[0] == 8
        assert conn.execute("select count(*) from system_settings").fetchone()[0] == 4
    finally:
        conn.close()

    down = _run_alembic(url, "downgrade", "f7a3b9c1d2e4")
    assert down.returncode == 0, down.stderr
    assert not (NEW_TABLES & _tables(db_file))
    assert len(_tables(db_file)) == 31

    reup = _run_alembic(url, "upgrade", "head")
    assert reup.returncode == 0, reup.stderr
    assert len(_tables(db_file)) == 57


def test_overall_schema_constraints_and_cascades(db):
    now = datetime.now(timezone.utc)
    user = User(username="dbu", email="dbu@example.test", password_hash="x", status="active")
    robot = Robot(robot_uid="rb-db-all", name="DB Rover")
    device = Device(device_id="dev-db-all", name="DB Device")
    db.add_all([user, robot, device])
    db.commit()

    # M08 irrigation event checks
    db.add(IrrigationEvent(command_id="irr-1", device_id=device.id, robot_id=robot.id, action="start", duration_seconds=60))
    db.commit()
    with pytest.raises(IntegrityError):
        db.add(IrrigationEvent(command_id="irr-bad", device_id=device.id, action="flood", duration_seconds=60))
        db.commit()
    db.rollback()
    with pytest.raises(IntegrityError):
        db.add(IrrigationSchedule(device_id=device.id, name="bad", start_time_utc="06:00", duration_seconds=0))
        db.commit()
    db.rollback()
    db.add(IrrigationSetting(device_id=device.id))
    db.commit()

    # M09 water constraints
    db.add(WaterTankReading(device_id=device.id, message_id="wt-1", tank_level_percent=75.0, recorded_at=now, received_at=now))
    db.commit()
    with pytest.raises(IntegrityError):
        db.add(WaterTankReading(device_id=device.id, message_id="wt-bad", tank_level_percent=120.0, recorded_at=now, received_at=now))
        db.commit()
    db.rollback()
    with pytest.raises(IntegrityError):
        db.add(WaterFlowReading(device_id=device.id, message_id="wf-bad", flow_rate_lpm=-1.0, recorded_at=now, received_at=now))
        db.commit()
    db.rollback()

    # M10 power constraints
    db.add(PowerReading(device_id=device.id, robot_id=robot.id, message_id="pw-1", battery_percent=80.0, recorded_at=now, received_at=now))
    db.commit()
    with pytest.raises(IntegrityError):
        db.add(PowerReading(device_id=device.id, message_id="pw-bad", battery_percent=105.0, recorded_at=now, received_at=now))
        db.commit()
    db.rollback()

    # M11 digital twin state unique per robot
    db.add(DigitalTwinState(robot_id=robot.id, state_json="{}"))
    db.add(DigitalTwinSnapshot(robot_id=robot.id, revision=1, sync_status="no_data", state_json="{}"))
    db.commit()
    with pytest.raises(IntegrityError):
        db.add(DigitalTwinState(robot_id=robot.id, state_json="{}"))
        db.commit()
    db.rollback()

    # M12 IoT broker & message checks
    with pytest.raises(IntegrityError):
        db.add(IotBrokerStatus(broker_name="bad-port", port=70000, status="not_integrated"))
        db.commit()
    db.rollback()
    db.add(IotMessage(device_id=device.id, direction="inbound", protocol="mqtt", topic="farm/test", message_id="m1", status="received"))
    db.commit()

    # M13 alert + notification cascade & M17 fault check
    alert = Alert(alert_uid="al-1", module="M09", category="water", severity="warning", message="Low tank")
    db.add(alert)
    db.commit()
    db.add(Notification(alert_id=alert.id, user_id=user.id, channel="in_app", status="pending"))
    db.add(SafetyFault(fault_uid="ft-1", robot_id=robot.id, device_id=device.id, fault_type="overheat", severity="critical", description="High temp"))
    db.commit()

    # M14/M15/M16 checks
    db.add(TelemetryAggregate(bucket_type="hourly", metric_group="soil", device_id=device.id, bucket_start=now, sample_count=5))
    db.add(ReportJob(report_uid="rep-1", requested_by_user_id=user.id, report_type="soil", format="csv"))
    db.add(SystemSetting(key="test.key", value_json="true"))
    db.add(RetentionPolicy(table_name="test_table", retention_days=30))
    db.commit()
    with pytest.raises(IntegrityError):
        db.add(ReportJob(report_uid="rep-bad", report_type="soil", format="exe"))
        db.commit()
    db.rollback()

    # M19-M22 AI confidence 0..1 constraint
    model = AiModelRegistry(model_name="leafnet", model_version="1.0", task_type="crop_disease")
    img = AiUploadedImage(image_uid="img-1", storage_path="uploads/x.jpg", mime_type="image/jpeg", size_bytes=1234, sha256="a" * 64)
    db.add_all([model, img])
    db.commit()
    with pytest.raises(IntegrityError):
        db.add(AiInferenceResult(result_uid="res-bad", task_type="crop_disease", model_name="leafnet", model_version="1.0", confidence=1.5))
        db.commit()
    db.rollback()

    # Backup record checks
    db.add(BackupRecord(backup_uid="bkp-1", filename="f.db", file_path="/b/f.db", size_bytes=100, sha256="b" * 64, integrity_check_result="ok"))
    db.commit()
    with pytest.raises(IntegrityError):
        db.add(BackupRecord(backup_uid="bkp-bad", filename="f.db", file_path="/b/f.db", size_bytes=-5, sha256="b" * 64, integrity_check_result="ok"))
        db.commit()
    db.rollback()

    # Delete alert cascades notifications; delete device cascades readings.
    db.delete(alert)
    db.delete(device)
    db.commit()
    assert db.query(Notification).count() == 0
    assert db.query(WaterTankReading).count() == 0
    assert db.query(PowerReading).count() == 0
    assert db.query(IrrigationEvent).count() == 0
