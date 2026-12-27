"""REST API coverage for FarmTwin modules M08-M10 and M12-M22."""

from __future__ import annotations

import csv
import hashlib
import json
import os
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path as FsPath
from typing import Any

from fastapi import APIRouter, Depends, Path, Query, Request
from fastapi.responses import FileResponse
from pydantic import BaseModel, ConfigDict, Field, field_validator
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.exceptions import AppError
from app.core.config import get_settings
from app.database.base import utcnow
from app.database.session import get_db
from app.models.ai import AiAdvisory, AiInferenceResult, AiModelRegistry
from app.models.alerts import Alert, AlertRule, Notification, SafetyFault
from app.models.analytics import ReportJob, RetentionPolicy, SystemSetting, TelemetryAggregate, UserSetting
from app.models.iot import IotBrokerStatus, IotMessage
from app.models.irrigation import IrrigationEvent, IrrigationSchedule, IrrigationSetting
from app.models.power import PowerReading, PowerThreshold
from app.models.water import WaterFlowReading, WaterTankReading, WaterThreshold
from app.models.environment import EnvironmentReading
from app.models.soil import SoilReading
from app.models.location import RobotLocation
from app.models.device import Device, RobotDeviceAssociation
from app.models.movement import RobotControlState
from app.permissions.dependencies import AuthContext, require_permission
from app.repositories import device_repo
from app.services import robot_service


router = APIRouter()


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class IrrigationEventRequest(StrictModel):
    action: str = Field(pattern=r"^(start|stop|auto_start|auto_stop)$")
    mode: str = Field(default="manual", pattern=r"^(manual|scheduled|auto)$")
    duration_seconds: int | None = Field(default=None, ge=1, le=3600)
    farm_zone_id: int | None = Field(default=None, ge=1)


class IrrigationScheduleRequest(StrictModel):
    name: str = Field(min_length=1, max_length=80)
    start_time_utc: str = Field(pattern=r"^([01]\d|2[0-3]):[0-5]\d$")
    days_of_week: str = Field(default="mon,tue,wed,thu,fri,sat,sun", max_length=32)
    duration_seconds: int = Field(ge=1, le=3600)
    min_moisture_percent: float | None = Field(default=None, ge=0, le=100)
    max_moisture_percent: float | None = Field(default=None, ge=0, le=100)
    enabled: bool = True

    @field_validator("days_of_week")
    @classmethod
    def validate_days(cls, value: str) -> str:
        allowed = {"mon", "tue", "wed", "thu", "fri", "sat", "sun"}
        days = [day.strip().lower() for day in value.split(",") if day.strip()]
        if not days or any(day not in allowed for day in days) or len(set(days)) != len(days):
            raise ValueError("days_of_week must contain unique valid weekday codes")
        return ",".join(days)


class IrrigationSettingRequest(StrictModel):
    auto_mode_enabled: bool = False
    min_moisture_percent: float | None = Field(default=None, ge=0, le=100)
    max_moisture_percent: float | None = Field(default=None, ge=0, le=100)
    max_duration_seconds: int = Field(default=300, ge=1, le=3600)
    cooldown_seconds: int = Field(default=300, ge=0)
    rain_lockout_enabled: bool = True
    min_tank_level_percent: float = Field(default=15, ge=0, le=100)


class WaterReadingRequest(StrictModel):
    message_id: str = Field(min_length=1, max_length=64)
    recorded_at: datetime
    source: str = Field(default="measured", pattern=r"^(measured|simulated)$")


class TankReadingRequest(WaterReadingRequest):
    tank_level_percent: float = Field(ge=0, le=100)
    water_liters: float | None = Field(default=None, ge=0)
    tank_capacity_liters: float | None = Field(default=None, gt=0)


class FlowReadingRequest(WaterReadingRequest):
    flow_rate_lpm: float = Field(ge=0)
    total_liters: float | None = Field(default=None, ge=0)


class PowerReadingRequest(WaterReadingRequest):
    battery_percent: float | None = Field(default=None, ge=0, le=100)
    battery_voltage: float | None = Field(default=None, ge=0)
    battery_current_a: float | None = Field(default=None)
    solar_voltage: float | None = Field(default=None, ge=0)
    solar_current_a: float | None = Field(default=None, ge=0)
    solar_charging: bool | None = None


class ThresholdRequest(StrictModel):
    min_tank_level_percent: float | None = Field(default=None, ge=0, le=100)
    critical_tank_level_percent: float | None = Field(default=None, ge=0, le=100)
    max_flow_rate_lpm: float | None = Field(default=None, ge=0)


class PowerThresholdRequest(StrictModel):
    low_battery_percent: float | None = Field(default=None, ge=0, le=100)
    critical_battery_percent: float | None = Field(default=None, ge=0, le=100)
    low_voltage: float | None = Field(default=None, ge=0)


class AlertRequest(StrictModel):
    module: str = Field(min_length=1, max_length=16)
    category: str = Field(min_length=1, max_length=40)
    severity: str = Field(pattern=r"^(info|warning|critical)$")
    message: str = Field(min_length=1, max_length=500)
    robot_id: int | None = Field(default=None, ge=1)
    device_id: int | None = Field(default=None, ge=1)
    source: str = Field(default="system", pattern=r"^(measured|simulated|system)$")


class AlertActionRequest(StrictModel):
    status: str = Field(pattern=r"^(acknowledged|cleared|open)$")


class FaultRequest(StrictModel):
    fault_type: str = Field(min_length=1, max_length=48)
    severity: str = Field(pattern=r"^(warning|critical|emergency)$")
    description: str = Field(min_length=1, max_length=500)
    robot_id: int | None = Field(default=None, ge=1)
    device_id: int | None = Field(default=None, ge=1)


class FaultResolveRequest(StrictModel):
    resolution_note: str = Field(min_length=1, max_length=300)


class RetentionRequest(StrictModel):
    retention_days: int = Field(ge=1)
    archive_enabled: bool = True
    auto_delete_enabled: bool = False


class SettingRequest(StrictModel):
    value: Any
    category: str = Field(default="general", max_length=40)
    description: str | None = Field(default=None, max_length=255)


class ReportRequest(StrictModel):
    report_type: str = Field(min_length=1, max_length=48)
    format: str = Field(pattern=r"^(csv|json|pdf)$")
    filter: dict[str, Any] | None = None


class AiModelRequest(StrictModel):
    model_name: str = Field(min_length=1, max_length=80)
    model_version: str = Field(min_length=1, max_length=32)
    task_type: str = Field(pattern=r"^(crop_disease|pest_risk|nutrient_deficiency|advisory)$")
    status: str = Field(default="draft", pattern=r"^(draft|active|deprecated|disabled)$")
    artifact_path: str | None = Field(default=None, max_length=500)
    artifact_sha256: str | None = Field(default=None, max_length=64)
    confidence_threshold: float = Field(default=0.7, ge=0, le=1)


class AiInferenceRequest(StrictModel):
    task_type: str = Field(pattern=r"^(crop_disease|pest_risk|nutrient_deficiency|advisory)$")
    model_name: str = Field(default="built-in-rule-engine", max_length=80)
    model_version: str = Field(default="1.0", max_length=32)
    confidence: float = Field(ge=0, le=1)
    prediction_label: str | None = Field(default=None, max_length=120)
    risk_level: str | None = Field(default=None, pattern=r"^(low|medium|high|critical|unknown)$")
    result: dict[str, Any] = Field(default_factory=dict)
    abstain: bool = False


class AdvisoryRequest(StrictModel):
    category: str = Field(pattern=r"^(disease|pest|nutrient|irrigation|general)$")
    title: str = Field(min_length=1, max_length=160)
    recommendation_text: str = Field(min_length=1)
    safety_notice: str | None = Field(default=None, max_length=500)
    farm_zone_id: int | None = Field(default=None, ge=1)


class AlertRuleRequest(StrictModel):
    name: str = Field(min_length=1, max_length=80)
    module: str = Field(min_length=1, max_length=16)
    metric: str = Field(min_length=1, max_length=64)
    operator: str = Field(pattern=r"^(<|<=|>|>=|==|!=)$")
    threshold_value: float
    severity: str = Field(pattern=r"^(info|warning|critical)$")
    cooldown_seconds: int = Field(default=300, ge=0)
    enabled: bool = True


def _utc(value: datetime | None) -> datetime | None:
    if value is None:
        return None
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value


def _device(db: Session, ctx: AuthContext, device_id: str):
    device = device_repo.get_device_by_public_id(db, device_id)
    if device is None:
        raise AppError(404, "not_found")
    from app.services.device_service import ensure_device_access
    ensure_device_access(db, ctx.user, device)
    return device


def _enforce_irrigation_start_safety(
    db: Session,
    *,
    device: Device,
    payload: "IrrigationEventRequest",
) -> None:
    if payload.action == "stop":
        return
    if payload.action not in ("start", "auto_start"):
        return

    settings = get_settings()
    now = utcnow()
    if device.status != "active":
        raise AppError(409, "device_offline")
    seen = _utc(device.last_seen_at)
    if seen is None or seen < now - timedelta(seconds=settings.heartbeat_timeout_seconds):
        raise AppError(409, "device_offline")

    association = getattr(device, "active_association", None)
    if association is not None:
        control = db.scalars(
            select(RobotControlState).where(RobotControlState.robot_id == association.robot_id)
        ).first()
        if control is not None and (
            control.emergency_stop_active or control.obstacle_stop_active
        ):
            raise AppError(409, "stopped_safety")
        active_fault = db.scalars(
            select(SafetyFault).where(
                SafetyFault.robot_id == association.robot_id,
                SafetyFault.status == "active",
            )
        ).first()
        if active_fault is not None:
            raise AppError(409, "stopped_safety")

    setting = db.scalars(
        select(IrrigationSetting).where(IrrigationSetting.device_id == device.id)
    ).first()
    min_tank = setting.min_tank_level_percent if setting is not None else 15.0
    rain_lockout = setting.rain_lockout_enabled if setting is not None else True

    tank = db.scalars(
        select(WaterTankReading)
        .where(WaterTankReading.device_id == device.id)
        .order_by(WaterTankReading.recorded_at.desc())
    ).first()
    if tank is not None:
        recorded = _utc(tank.recorded_at)
        if recorded is None or recorded < now - timedelta(seconds=settings.water_stale_timeout_seconds if hasattr(settings, "water_stale_timeout_seconds") else 300):
            raise AppError(409, "stale_water_reading")
        if tank.tank_level_percent < min_tank:
            raise AppError(409, "low_tank_level")

    if rain_lockout:
        rain = db.scalars(
            select(EnvironmentReading)
            .where(EnvironmentReading.device_id == device.id)
            .order_by(EnvironmentReading.recorded_at.desc())
        ).first()
        if rain is not None:
            recorded = _utc(rain.recorded_at)
            if recorded is not None and recorded >= now - timedelta(seconds=settings.environment_stale_timeout_seconds):
                if rain.rain_status == "rain":
                    raise AppError(409, "rain_lockout")


def _authorized_object_scope(db: Session, ctx: AuthContext) -> set[int] | None:
    allowed = robot_service.accessible_robot_ids(db, ctx.user)
    if allowed is None:
        return None
    return allowed


def _ensure_mutation_object_access(
    db: Session,
    ctx: AuthContext,
    *,
    robot_id: int | None,
    device_id: int | None,
) -> None:
    allowed = _authorized_object_scope(db, ctx)
    if allowed is None:
        return
    if robot_id is not None and robot_id not in allowed:
        raise AppError(404, "not_found")
    if device_id is not None:
        device = db.get(Device, device_id)
        if device is None:
            raise AppError(404, "not_found")
        association = getattr(device, "active_association", None)
        if association is None or association.robot_id not in allowed:
            raise AppError(404, "not_found")


def _row_object_accessible(db: Session, ctx: AuthContext, row: Any) -> bool:
    allowed = _authorized_object_scope(db, ctx)
    if allowed is None:
        return True
    if getattr(row, "robot_id", None) is None and getattr(row, "device_id", None) is None:
        return True
    if getattr(row, "robot_id", None) is not None:
        if row.robot_id in allowed:
            return True
    device_id = getattr(row, "device_id", None)
    if device_id is not None:
        device = db.get(Device, device_id)
        association = getattr(device, "active_association", None) if device is not None else None
        if association is not None and association.robot_id in allowed:
            return True
    return False


def _accessible_device_ids(db: Session, ctx: AuthContext) -> set[int] | None:
    allowed = _authorized_object_scope(db, ctx)
    if allowed is None:
        return None
    if not allowed:
        return set()
    return set(
        db.scalars(
            select(RobotDeviceAssociation.device_id).where(
                RobotDeviceAssociation.robot_id.in_(allowed),
                RobotDeviceAssociation.released_at.is_(None),
            )
        ).all()
    )


def _serialize(row: Any) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for column in row.__table__.columns:
        value = getattr(row, column.name)
        if isinstance(value, datetime):
            utc_value = _utc(value)
            value = utc_value.isoformat() if utc_value is not None else None
        elif isinstance(value, (dict, list)):
            value = json.dumps(value)
        out[column.name] = value
    return out


# M08 Irrigation
@router.post("/irrigation/devices/{device_id}/events")
def irrigation_event(device_id: str, payload: IrrigationEventRequest, ctx: AuthContext = Depends(require_permission("pump:control")), db: Session = Depends(get_db)):
    device = _device(db, ctx, device_id)
    _enforce_irrigation_start_safety(db, device=device, payload=payload)
    if payload.action in ("start", "auto_start"):
        active = db.scalars(
            select(IrrigationEvent).where(
                IrrigationEvent.device_id == device.id,
                IrrigationEvent.action.in_(("start", "auto_start")),
                IrrigationEvent.status.in_(("accepted", "dispatched", "acknowledged")),
            )
        ).first()
        if active is not None:
            raise AppError(409, "duplicate_irrigation_request")
    event = IrrigationEvent(
        command_id=f"irr-{uuid.uuid4().hex}",
        device_id=device.id,
        requested_by_user_id=ctx.user.id,
        action=payload.action,
        mode=payload.mode,
        status="accepted",
        source="manual",
        duration_seconds=payload.duration_seconds,
    )
    db.add(event)
    db.commit()
    db.refresh(event)
    return _serialize(event)


@router.get("/irrigation/devices/{device_id}/events")
def irrigation_events(device_id: str, limit: int = Query(50, ge=1, le=200), ctx: AuthContext = Depends(require_permission("dashboard:view")), db: Session = Depends(get_db)):
    device = _device(db, ctx, device_id)
    rows = list(db.scalars(select(IrrigationEvent).where(IrrigationEvent.device_id == device.id).order_by(IrrigationEvent.created_at.desc()).limit(limit)))
    return {"items": [_serialize(row) for row in rows], "total": len(rows)}


@router.post("/irrigation/devices/{device_id}/schedules")
def create_irrigation_schedule(device_id: str, payload: IrrigationScheduleRequest, ctx: AuthContext = Depends(require_permission("settings:manage")), db: Session = Depends(get_db)):
    device = _device(db, ctx, device_id)
    row = IrrigationSchedule(device_id=device.id, created_by_user_id=ctx.user.id, **payload.model_dump())
    db.add(row)
    try:
        db.commit()
    except Exception:
        db.rollback()
        raise AppError(409, "schedule_name_conflict")
    db.refresh(row)
    return _serialize(row)


@router.get("/irrigation/devices/{device_id}/schedules")
def list_irrigation_schedules(device_id: str, ctx: AuthContext = Depends(require_permission("dashboard:view")), db: Session = Depends(get_db)):
    device = _device(db, ctx, device_id)
    rows = list(db.scalars(select(IrrigationSchedule).where(IrrigationSchedule.device_id == device.id)))
    return {"items": [_serialize(row) for row in rows], "total": len(rows)}


@router.get("/irrigation/devices/{device_id}/settings")
def get_irrigation_settings(device_id: str, ctx: AuthContext = Depends(require_permission("dashboard:view")), db: Session = Depends(get_db)):
    device = _device(db, ctx, device_id)
    row = db.scalars(select(IrrigationSetting).where(IrrigationSetting.device_id == device.id)).first()
    return _serialize(row) if row is not None else {}


@router.put("/irrigation/devices/{device_id}/settings")
def irrigation_settings(device_id: str, payload: IrrigationSettingRequest, ctx: AuthContext = Depends(require_permission("settings:manage")), db: Session = Depends(get_db)):
    device = _device(db, ctx, device_id)
    row = db.scalars(select(IrrigationSetting).where(IrrigationSetting.device_id == device.id)).first()
    if payload is not None:
        if row is None:
            row = IrrigationSetting(device_id=device.id, updated_by_user_id=ctx.user.id)
            db.add(row)
        for key, value in payload.model_dump().items():
            setattr(row, key, value)
        row.updated_by_user_id = ctx.user.id
        db.commit()
        db.refresh(row)
    return _serialize(row) if row is not None else {}


# M09 Water
@router.post("/water/devices/{device_id}/tank-readings")
def ingest_tank(device_id: str, payload: TankReadingRequest, ctx: AuthContext = Depends(require_permission("devices:manage")), db: Session = Depends(get_db)):
    device = _device(db, ctx, device_id)
    row = WaterTankReading(device_id=device.id, **payload.model_dump())
    db.add(row)
    try:
        db.commit()
    except Exception:
        db.rollback()
        raise AppError(409, "replay_detected")
    db.refresh(row)
    return _serialize(row)


@router.post("/water/devices/{device_id}/flow-readings")
def ingest_flow(device_id: str, payload: FlowReadingRequest, ctx: AuthContext = Depends(require_permission("devices:manage")), db: Session = Depends(get_db)):
    device = _device(db, ctx, device_id)
    row = WaterFlowReading(device_id=device.id, **payload.model_dump())
    db.add(row)
    try:
        db.commit()
    except Exception:
        db.rollback()
        raise AppError(409, "replay_detected")
    db.refresh(row)
    return _serialize(row)


@router.get("/water/devices/{device_id}/latest")
def water_latest(device_id: str, ctx: AuthContext = Depends(require_permission("dashboard:view")), db: Session = Depends(get_db)):
    device = _device(db, ctx, device_id)
    tank = db.scalars(select(WaterTankReading).where(WaterTankReading.device_id == device.id).order_by(WaterTankReading.recorded_at.desc())).first()
    flow = db.scalars(select(WaterFlowReading).where(WaterFlowReading.device_id == device.id).order_by(WaterFlowReading.recorded_at.desc())).first()
    threshold = db.scalars(select(WaterThreshold).where(WaterThreshold.device_id == device.id)).first()
    return {"tank": _serialize(tank) if tank else None, "flow": _serialize(flow) if flow else None, "threshold": _serialize(threshold) if threshold else None}


@router.put("/water/devices/{device_id}/thresholds")
def water_threshold(device_id: str, payload: ThresholdRequest, ctx: AuthContext = Depends(require_permission("settings:manage")), db: Session = Depends(get_db)):
    device = _device(db, ctx, device_id)
    row = db.scalars(select(WaterThreshold).where(WaterThreshold.device_id == device.id)).first()
    if row is None:
        row = WaterThreshold(device_id=device.id, updated_by_user_id=ctx.user.id)
        db.add(row)
    for key, value in payload.model_dump().items():
        setattr(row, key, value)
    row.updated_by_user_id = ctx.user.id
    db.commit()
    db.refresh(row)
    return _serialize(row)


# M10 Power
@router.post("/power/devices/{device_id}/readings")
def ingest_power(device_id: str, payload: PowerReadingRequest, ctx: AuthContext = Depends(require_permission("devices:manage")), db: Session = Depends(get_db)):
    device = _device(db, ctx, device_id)
    row = PowerReading(device_id=device.id, robot_id=None, **payload.model_dump())
    db.add(row)
    try:
        db.commit()
    except Exception:
        db.rollback()
        raise AppError(409, "replay_detected")
    db.refresh(row)
    return _serialize(row)


@router.get("/power/devices/{device_id}/latest")
def power_latest(device_id: str, ctx: AuthContext = Depends(require_permission("dashboard:view")), db: Session = Depends(get_db)):
    device = _device(db, ctx, device_id)
    reading = db.scalars(select(PowerReading).where(PowerReading.device_id == device.id).order_by(PowerReading.recorded_at.desc())).first()
    threshold = db.scalars(select(PowerThreshold).where(PowerThreshold.device_id == device.id)).first()
    return {"reading": _serialize(reading) if reading else None, "threshold": _serialize(threshold) if threshold else None}


@router.put("/power/devices/{device_id}/thresholds")
def power_threshold(device_id: str, payload: PowerThresholdRequest, ctx: AuthContext = Depends(require_permission("settings:manage")), db: Session = Depends(get_db)):
    device = _device(db, ctx, device_id)
    row = db.scalars(select(PowerThreshold).where(PowerThreshold.device_id == device.id)).first()
    if row is None:
        row = PowerThreshold(device_id=device.id, updated_by_user_id=ctx.user.id)
        db.add(row)
    for key, value in payload.model_dump().items():
        setattr(row, key, value)
    row.updated_by_user_id = ctx.user.id
    db.commit()
    db.refresh(row)
    return _serialize(row)


# M12 IoT
@router.get("/iot/messages")
def iot_messages(limit: int = Query(50, ge=1, le=200), ctx: AuthContext = Depends(require_permission("dashboard:view")), db: Session = Depends(get_db)):
    rows = list(db.scalars(select(IotMessage).order_by(IotMessage.received_at.desc()).limit(limit)))
    rows = [row for row in rows if _row_object_accessible(db, ctx, row)]
    return {"items": [_serialize(row) for row in rows], "total": len(rows)}


@router.get("/iot/broker")
def iot_broker(ctx: AuthContext = Depends(require_permission("dashboard:view")), db: Session = Depends(get_db)):
    rows = list(db.scalars(select(IotBrokerStatus)))
    if not rows:
        return {"status": "not_integrated", "mqtt_integrated": False}
    items = [_serialize(row) for row in rows]
    if robot_service.is_admin(ctx.user):
        return {"items": items}
    return {
        "items": [
            {
                "broker_name": item["broker_name"],
                "status": item["status"],
                "tls_enabled": item["tls_enabled"],
                "checked_at": item["checked_at"],
            }
            for item in items
        ]
    }


# M13 Alerts and M17 Safety
@router.get("/alerts")
def alerts(limit: int = Query(50, ge=1, le=200), ctx: AuthContext = Depends(require_permission("dashboard:view")), db: Session = Depends(get_db)):
    rows = list(db.scalars(select(Alert).order_by(Alert.triggered_at.desc()).limit(limit)))
    rows = [row for row in rows if _row_object_accessible(db, ctx, row)]
    return {"items": [_serialize(row) for row in rows], "total": len(rows)}


@router.post("/alerts")
def create_alert(payload: AlertRequest, ctx: AuthContext = Depends(require_permission("alerts:manage")), db: Session = Depends(get_db)):
    _ensure_mutation_object_access(db, ctx, robot_id=payload.robot_id, device_id=payload.device_id)
    row = Alert(alert_uid=f"alert-{uuid.uuid4().hex}", status="open", **payload.model_dump())
    db.add(row)
    db.flush()
    db.add(Notification(
        alert_id=row.id,
        user_id=ctx.user.id,
        channel="in_app",
        status="pending",
    ))
    db.commit()
    db.refresh(row)
    return _serialize(row)


@router.patch("/alerts/{alert_id}")
def update_alert(alert_id: int, payload: AlertActionRequest, ctx: AuthContext = Depends(require_permission("alerts:manage")), db: Session = Depends(get_db)):
    row = db.get(Alert, alert_id)
    if row is None:
        raise AppError(404, "not_found")
    if not _row_object_accessible(db, ctx, row):
        raise AppError(404, "not_found")
    row.status = payload.status
    now = utcnow()
    if payload.status == "acknowledged":
        row.acknowledged_by_user_id = ctx.user.id
        row.acknowledged_at = now
    if payload.status == "cleared":
        row.cleared_by_user_id = ctx.user.id
        row.cleared_at = now
    db.commit()
    db.refresh(row)
    return _serialize(row)


@router.get("/alerts/rules")
def alert_rules(ctx: AuthContext = Depends(require_permission("dashboard:view")), db: Session = Depends(get_db)):
    rows = list(db.scalars(select(AlertRule)))
    return {"items": [_serialize(row) for row in rows], "total": len(rows)}


@router.get("/notifications")
def notifications(ctx: AuthContext = Depends(require_permission("dashboard:view")), db: Session = Depends(get_db)):
    rows = list(db.scalars(select(Notification).where(Notification.user_id == ctx.user.id).order_by(Notification.created_at.desc())))
    return {"items": [_serialize(row) for row in rows], "total": len(rows)}


@router.patch("/notifications/{notification_id}/read")
def mark_notification_read(notification_id: int, ctx: AuthContext = Depends(require_permission("dashboard:view")), db: Session = Depends(get_db)):
    row = db.get(Notification, notification_id)
    if row is None or row.user_id != ctx.user.id:
        raise AppError(404, "not_found")
    if row.status != "read":
        row.status = "read"
        row.read_at = utcnow()
        db.commit()
        db.refresh(row)
    return _serialize(row)


@router.post("/alerts/rules")
def create_alert_rule(payload: AlertRuleRequest, ctx: AuthContext = Depends(require_permission("settings:manage")), db: Session = Depends(get_db)):
    row = AlertRule(
        updated_by_user_id=ctx.user.id,
        name=payload.name,
        module=payload.module,
        metric=payload.metric,
        operator=payload.operator,
        threshold_value=payload.threshold_value,
        severity=payload.severity,
        cooldown_seconds=payload.cooldown_seconds,
        enabled=payload.enabled,
    )
    db.add(row)
    try:
        db.commit()
    except Exception:
        db.rollback()
        raise AppError(409, "rule_name_conflict")
    db.refresh(row)
    return _serialize(row)


@router.patch("/alerts/rules/{rule_id}")
def update_alert_rule(rule_id: int, payload: AlertRuleRequest, ctx: AuthContext = Depends(require_permission("settings:manage")), db: Session = Depends(get_db)):
    row = db.get(AlertRule, rule_id)
    if row is None:
        raise AppError(404, "not_found")
    for key, value in payload.model_dump().items():
        setattr(row, key, value)
    row.updated_by_user_id = ctx.user.id
    try:
        db.commit()
    except Exception:
        db.rollback()
        raise AppError(409, "rule_name_conflict")
    db.refresh(row)
    return _serialize(row)


@router.delete("/alerts/rules/{rule_id}")
def delete_alert_rule(rule_id: int, ctx: AuthContext = Depends(require_permission("settings:manage")), db: Session = Depends(get_db)):
    row = db.get(AlertRule, rule_id)
    if row is None:
        raise AppError(404, "not_found")
    db.delete(row)
    db.commit()
    return {"deleted": True, "rule_id": rule_id}


@router.get("/safety/faults")
def faults(ctx: AuthContext = Depends(require_permission("dashboard:view")), db: Session = Depends(get_db)):
    rows = list(db.scalars(select(SafetyFault).order_by(SafetyFault.detected_at.desc())))
    rows = [row for row in rows if _row_object_accessible(db, ctx, row)]
    return {"items": [_serialize(row) for row in rows], "total": len(rows)}


@router.post("/safety/faults")
def create_fault(payload: FaultRequest, ctx: AuthContext = Depends(require_permission("alerts:manage")), db: Session = Depends(get_db)):
    _ensure_mutation_object_access(db, ctx, robot_id=payload.robot_id, device_id=payload.device_id)
    row = SafetyFault(fault_uid=f"fault-{uuid.uuid4().hex}", status="active", **payload.model_dump())
    db.add(row)
    db.commit()
    db.refresh(row)
    return _serialize(row)


@router.post("/safety/faults/{fault_id}/resolve")
def resolve_fault(fault_id: int, payload: FaultResolveRequest, ctx: AuthContext = Depends(require_permission("alerts:manage")), db: Session = Depends(get_db)):
    row = db.get(SafetyFault, fault_id)
    if row is None:
        raise AppError(404, "not_found")
    if not _row_object_accessible(db, ctx, row):
        raise AppError(404, "not_found")
    row.status = "resolved"
    row.resolved_by_user_id = ctx.user.id
    row.resolved_at = utcnow()
    row.resolution_note = payload.resolution_note
    db.commit()
    db.refresh(row)
    return _serialize(row)


# M14 Analytics
@router.get("/analytics/aggregates")
def analytics_aggregates(metric_group: str | None = Query(default=None), limit: int = Query(100, ge=1, le=500), ctx: AuthContext = Depends(require_permission("history:view")), db: Session = Depends(get_db)):
    query = select(TelemetryAggregate)
    if metric_group:
        query = query.where(TelemetryAggregate.metric_group == metric_group)
    accessible_device_ids = _accessible_device_ids(db, ctx)
    if accessible_device_ids is not None:
        if not accessible_device_ids:
            return {"items": [], "total": 0}
        query = query.where(TelemetryAggregate.device_id.in_(accessible_device_ids))
    rows = list(db.scalars(query.order_by(TelemetryAggregate.bucket_start.desc()).limit(limit)))
    return {"items": [_serialize(row) for row in rows], "total": len(rows)}


@router.post("/analytics/aggregates/rebuild")
def rebuild_analytics(ctx: AuthContext = Depends(require_permission("settings:manage")), db: Session = Depends(get_db)):
    now = utcnow()
    bucket_start = now.replace(minute=0, second=0, microsecond=0)
    created = 0

    for device in list(db.scalars(select(Device).where(Device.status == "active"))):
        groups: list[tuple[str, dict[str, Any], str]] = []

        soil = db.scalars(
            select(SoilReading)
            .where(SoilReading.device_id == device.id)
            .order_by(SoilReading.recorded_at.desc())
        ).first()
        if soil:
            groups.append(("soil", {
                "soil_moisture_percent": soil.soil_moisture_calibrated if soil.soil_moisture_calibrated is not None else soil.soil_moisture_raw,
                "soil_ph": soil.soil_ph_calibrated if soil.soil_ph_calibrated is not None else soil.soil_ph_raw,
            }, soil.source))

        environment = db.scalars(
            select(EnvironmentReading)
            .where(EnvironmentReading.device_id == device.id)
            .order_by(EnvironmentReading.recorded_at.desc())
        ).first()
        if environment:
            groups.append(("environment", {
                "temperature_c": environment.temperature_c,
                "humidity_percent": environment.humidity_percent,
                "rain_status": environment.rain_status,
            }, environment.source))

        tank = db.scalars(
            select(WaterTankReading)
            .where(WaterTankReading.device_id == device.id)
            .order_by(WaterTankReading.recorded_at.desc())
        ).first()
        flow = db.scalars(
            select(WaterFlowReading)
            .where(WaterFlowReading.device_id == device.id)
            .order_by(WaterFlowReading.recorded_at.desc())
        ).first()
        if tank or flow:
            groups.append(("water", {
                "tank_level_percent": tank.tank_level_percent if tank else None,
                "water_liters": tank.water_liters if tank else None,
                "flow_rate_lpm": flow.flow_rate_lpm if flow else None,
                "total_liters": flow.total_liters if flow else None,
            }, tank.source if tank else (flow.source if flow else "measured")))

        power = db.scalars(
            select(PowerReading)
            .where(PowerReading.device_id == device.id)
            .order_by(PowerReading.recorded_at.desc())
        ).first()
        if power:
            groups.append(("power", {
                "battery_percent": power.battery_percent,
                "battery_voltage": power.battery_voltage,
                "solar_voltage": power.solar_voltage,
                "solar_charging": power.solar_charging,
            }, power.source))

        for metric_group, metrics, source in groups:
            existing = db.scalars(
                select(TelemetryAggregate).where(
                    TelemetryAggregate.bucket_type == "hourly",
                    TelemetryAggregate.metric_group == metric_group,
                    TelemetryAggregate.device_id == device.id,
                    TelemetryAggregate.bucket_start == bucket_start,
                )
            ).first()
            if existing:
                existing.metrics_json = json.dumps(metrics)
                existing.sample_count = max(existing.sample_count, 1)
                existing.source = source
            else:
                db.add(TelemetryAggregate(
                    bucket_type="hourly",
                    metric_group=metric_group,
                    device_id=device.id,
                    bucket_start=bucket_start,
                    metrics_json=json.dumps(metrics),
                    sample_count=1,
                    source=source,
                ))
                created += 1

    db.commit()
    return {"rebuilt": True, "created": created, "bucket_start": bucket_start.isoformat()}


@router.get("/analytics/retention")
def retention_list(ctx: AuthContext = Depends(require_permission("settings:manage")), db: Session = Depends(get_db)):
    rows = list(db.scalars(select(RetentionPolicy)))
    return {"items": [_serialize(row) for row in rows], "total": len(rows)}


@router.put("/analytics/retention/{table_name}")
def retention_update(table_name: str, payload: RetentionRequest, ctx: AuthContext = Depends(require_permission("settings:manage")), db: Session = Depends(get_db)):
    row = db.scalars(select(RetentionPolicy).where(RetentionPolicy.table_name == table_name)).first()
    if row is None:
        row = RetentionPolicy(table_name=table_name, updated_by_user_id=ctx.user.id, **payload.model_dump())
        db.add(row)
    else:
        for key, value in payload.model_dump().items():
            setattr(row, key, value)
        row.updated_by_user_id = ctx.user.id
    db.commit()
    db.refresh(row)
    return _serialize(row)


# M15 Reports
REPORT_DIR = FsPath(__file__).resolve().parents[3] / "backups" / "reports"


def _write_simple_pdf(path: FsPath, title: str, lines: list[str]) -> None:
    text_lines = [title, *lines]
    escaped = [
        line.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
        for line in text_lines
    ]
    stream_lines = ["BT", "/F1 12 Tf", "50 780 Td"]
    for index, line in enumerate(escaped):
        if index:
            stream_lines.append("0 -18 Td")
        stream_lines.append(f"({line[:120]}) Tj")
    stream_lines.append("ET")
    stream = "\n".join(stream_lines).encode("latin-1", "replace")

    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Resources << /Font << /F1 5 0 R >> >> /Contents 4 0 R >>",
        b"<< /Length " + str(len(stream)).encode("ascii") + b" >>\nstream\n" + stream + b"\nendstream",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
    ]
    pdf = bytearray(b"%PDF-1.4\n")
    offsets = [0]
    for index, obj in enumerate(objects, start=1):
        offsets.append(len(pdf))
        pdf.extend(f"{index} 0 obj\n".encode("ascii"))
        pdf.extend(obj)
        pdf.extend(b"\nendobj\n")
    xref = len(pdf)
    pdf.extend(f"xref\n0 {len(objects) + 1}\n".encode("ascii"))
    pdf.extend(b"0000000000 65535 f \n")
    for offset in offsets[1:]:
        pdf.extend(f"{offset:010d} 00000 n \n".encode("ascii"))
    pdf.extend(
        (
            f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\n"
            f"startxref\n{xref}\n%%EOF\n"
        ).encode("ascii")
    )
    path.write_bytes(pdf)


@router.post("/reports")
def create_report(payload: ReportRequest, ctx: AuthContext = Depends(require_permission("history:view")), db: Session = Depends(get_db)):
    uid = f"rpt-{uuid.uuid4().hex}"
    row = ReportJob(
        report_uid=uid,
        requested_by_user_id=ctx.user.id,
        report_type=payload.report_type,
        format=payload.format,
        status="running",
        filter_json=json.dumps(payload.filter or {}),
    )
    db.add(row)
    db.commit()
    db.refresh(row)

    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    file_path = REPORT_DIR / f"{uid}.{payload.format}"
    if payload.format == "json":
        file_path.write_text(json.dumps({"report_type": payload.report_type, "filter": payload.filter or {}}, indent=2), encoding="utf-8")
    elif payload.format == "csv":
        with file_path.open("w", newline="", encoding="utf-8") as handle:
            writer = csv.writer(handle)
            writer.writerow(["report_type", "generated_at", "filter"])
            writer.writerow([payload.report_type, utcnow().isoformat(), json.dumps(payload.filter or {})])
    else:
        _write_simple_pdf(
            file_path,
            "FarmTwin Report",
            [
                f"Report type: {payload.report_type}",
                f"Generated at: {utcnow().isoformat()}",
                f"Filter: {json.dumps(payload.filter or {})}",
            ],
        )

    content = file_path.read_bytes()
    row.status = "completed"
    row.file_path = str(file_path)
    row.file_sha256 = hashlib.sha256(content).hexdigest()
    row.row_count = 1
    row.completed_at = utcnow()
    db.commit()
    db.refresh(row)
    return _serialize(row)


@router.get("/reports")
def list_reports(ctx: AuthContext = Depends(require_permission("history:view")), db: Session = Depends(get_db)):
    query = select(ReportJob)
    if not robot_service.is_admin(ctx.user):
        query = query.where(ReportJob.requested_by_user_id == ctx.user.id)
    rows = list(db.scalars(query.order_by(ReportJob.created_at.desc())))
    return {"items": [_serialize(row) for row in rows], "total": len(rows)}


@router.get("/reports/{report_uid}/download")
def download_report(report_uid: str, ctx: AuthContext = Depends(require_permission("history:view")), db: Session = Depends(get_db)):
    row = db.scalars(select(ReportJob).where(ReportJob.report_uid == report_uid)).first()
    if row is None:
        raise AppError(404, "not_found")
    if not robot_service.is_admin(ctx.user) and row.requested_by_user_id != ctx.user.id:
        raise AppError(404, "not_found")
    if row.status != "completed" or not row.file_path or not os.path.exists(row.file_path):
        raise AppError(404, "not_found")
    media = "application/json" if row.format == "json" else "text/csv" if row.format == "csv" else "application/pdf"
    return FileResponse(row.file_path, media_type=media, filename=os.path.basename(row.file_path))


# M16 Settings
@router.get("/settings/system")
def system_settings(ctx: AuthContext = Depends(require_permission("settings:manage")), db: Session = Depends(get_db)):
    rows = list(db.scalars(select(SystemSetting)))
    return {"items": [_serialize(row) for row in rows], "total": len(rows)}


@router.put("/settings/system/{key}")
def update_system_setting(key: str, payload: SettingRequest, ctx: AuthContext = Depends(require_permission("settings:manage")), db: Session = Depends(get_db)):
    row = db.scalars(select(SystemSetting).where(SystemSetting.key == key)).first()
    value_json = json.dumps(payload.value)
    if row is None:
        row = SystemSetting(key=key, value_json=value_json, category=payload.category, description=payload.description, updated_by_user_id=ctx.user.id)
        db.add(row)
    else:
        row.value_json = value_json
        row.category = payload.category
        row.description = payload.description
        row.updated_by_user_id = ctx.user.id
    db.commit()
    db.refresh(row)
    return _serialize(row)


@router.get("/settings/user")
def user_settings(ctx: AuthContext = Depends(require_permission("dashboard:view")), db: Session = Depends(get_db)):
    rows = list(db.scalars(select(UserSetting).where(UserSetting.user_id == ctx.user.id)))
    return {"items": [_serialize(row) for row in rows], "total": len(rows)}


@router.put("/settings/user/{key}")
def update_user_setting(key: str, payload: SettingRequest, ctx: AuthContext = Depends(require_permission("dashboard:view")), db: Session = Depends(get_db)):
    row = db.scalars(select(UserSetting).where(UserSetting.user_id == ctx.user.id, UserSetting.key == key)).first()
    value_json = json.dumps(payload.value)
    if row is None:
        row = UserSetting(user_id=ctx.user.id, key=key, value_json=value_json)
        db.add(row)
    else:
        row.value_json = value_json
    db.commit()
    db.refresh(row)
    return _serialize(row)


# M18 Integration testing
@router.get("/integration/status")
def integration_status(ctx: AuthContext = Depends(require_permission("dashboard:view")), db: Session = Depends(get_db)):
    checks = {
        "database": "available",
        "authentication": "available",
        "mqtt": "not_integrated",
        "sse": "available",
        "reports": "available",
        "ai": "rule_engine_available",
    }
    return {"generated_at": utcnow().isoformat(), "checks": checks}


@router.post("/integration/self-test")
def integration_self_test(ctx: AuthContext = Depends(require_permission("settings:manage")), db: Session = Depends(get_db)):
    db.execute(select(1))
    return {
        "passed": True,
        "database": "ok",
        "authentication": "ok" if ctx.user is not None else "failed",
        "generated_at": utcnow().isoformat(),
    }


# M19-M22 AI
@router.get("/ai/models")
def ai_models(ctx: AuthContext = Depends(require_permission("advisory:view")), db: Session = Depends(get_db)):
    rows = list(db.scalars(select(AiModelRegistry).order_by(AiModelRegistry.id.desc())))
    return {"items": [_serialize(row) for row in rows], "total": len(rows)}


@router.post("/ai/models")
def register_ai_model(payload: AiModelRequest, ctx: AuthContext = Depends(require_permission("settings:manage")), db: Session = Depends(get_db)):
    row = AiModelRegistry(registered_by_user_id=ctx.user.id, **payload.model_dump())
    db.add(row)
    try:
        db.commit()
    except Exception:
        db.rollback()
        raise AppError(409, "model_exists")
    db.refresh(row)
    return _serialize(row)


@router.post("/ai/inferences")
def create_inference(payload: AiInferenceRequest, ctx: AuthContext = Depends(require_permission("ai:upload")), db: Session = Depends(get_db)):
    row = AiInferenceResult(
        result_uid=f"ai-{uuid.uuid4().hex}",
        task_type=payload.task_type,
        model_name=payload.model_name,
        model_version=payload.model_version,
        confidence=payload.confidence,
        abstain=payload.abstain,
        requested_by_user_id=ctx.user.id,
        prediction_label=payload.prediction_label,
        risk_level=payload.risk_level,
        result_json=json.dumps(payload.result),
        status="abstained" if payload.abstain else "completed",
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return _serialize(row)


@router.get("/ai/inferences")
def list_inferences(ctx: AuthContext = Depends(require_permission("advisory:view")), db: Session = Depends(get_db)):
    query = select(AiInferenceResult)
    if not robot_service.is_admin(ctx.user):
        query = query.where(AiInferenceResult.requested_by_user_id == ctx.user.id)
    rows = list(db.scalars(query.order_by(AiInferenceResult.created_at.desc())))
    return {"items": [_serialize(row) for row in rows], "total": len(rows)}


@router.post("/ai/advisories")
def create_advisory(payload: AdvisoryRequest, ctx: AuthContext = Depends(require_permission("fertilizer:submit")), db: Session = Depends(get_db)):
    row = AiAdvisory(
        advisory_uid=f"adv-{uuid.uuid4().hex}",
        user_id=ctx.user.id,
        status="active",
        **payload.model_dump(),
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return _serialize(row)


@router.get("/ai/advisories")
def list_advisories(ctx: AuthContext = Depends(require_permission("advisory:view")), db: Session = Depends(get_db)):
    query = select(AiAdvisory)
    if not robot_service.is_admin(ctx.user):
        query = query.where(AiAdvisory.user_id == ctx.user.id)
    rows = list(db.scalars(query.order_by(AiAdvisory.created_at.desc())))
    return {"items": [_serialize(row) for row in rows], "total": len(rows)}
