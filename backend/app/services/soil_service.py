"""Soil monitoring service (M04): ingest, latest, history, calibration, thresholds."""

from __future__ import annotations

from datetime import datetime

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.device_security import verify_device_secret
from app.core.exceptions import AppError, validation_error
from app.core.rate_limit import (
    enforce_device_auth_rate_limit,
    enforce_soil_ingest_rate_limit,
)
from app.database.base import ensure_utc, utcnow
from app.models.device import Device, DeviceCredential
from app.models.soil import (
    CROP_PROFILES,
    SOIL_SCHEMA_VERSION,
    CropSoilProfile,
    SoilCalibration,
    SoilReading,
    SoilThreshold,
)
from app.models.user import User
from app.repositories import device_repo, location_repo, soil_repo
from app.services import audit_service, device_service, robot_service
from app.schemas.soil import (
    CropSoilProfileListResponse,
    CropSoilProfileResponse,
    DeviceSoilThresholdResponse,
    SoilCalibrationResponse,
    SoilHistoryResponse,
    SoilLatestItem,
    SoilLatestResponse,
    SoilReadingItem,
    SoilTelemetryResponse,
)

_DUMMY_SECRET_HASH = "0" * 64
_THRESHOLD_FIELDS = (
    "moisture_min_percent",
    "moisture_max_percent",
    "ph_min",
    "ph_max",
)


# ---------------------------------------------------------------------------
# Device authentication for telemetry ingest (reuses the M02 credential model)
# ---------------------------------------------------------------------------


def _auth_failed(
    db: Session,
    *,
    device_id: str | None,
    source_ip: str | None,
    reason: str,
) -> AppError:
    audit_service.record_event(
        db,
        "device_auth_failed",
        ip_address=source_ip,
        metadata={
            "device_id": (device_id or "")[:32] or None,
            "reason": reason,
        },
    )
    db.commit()
    return AppError(
        401,
        "invalid_device_credentials",
        headers={"WWW-Authenticate": "Device"},
    )


def _authenticate_device(
    db: Session,
    *,
    path_device_id: str,
    header_device_id: str | None,
    device_secret: str | None,
    source_ip: str | None,
) -> tuple[Device, DeviceCredential]:
    device: Device | None = None
    if header_device_id and len(header_device_id) <= 64:
        device = device_repo.get_device_by_public_id(db, header_device_id)
    credential = (
        device_repo.get_active_credential(db, device.id) if device else None
    )
    target_hash = credential.secret_hash if credential else _DUMMY_SECRET_HASH
    supplied = device_secret or ""
    valid_secret = verify_device_secret(supplied, target_hash) if supplied else False

    if header_device_id is None or device_secret is None:
        raise _auth_failed(
            db,
            device_id=path_device_id,
            source_ip=source_ip,
            reason="missing_credentials",
        )
    if header_device_id != path_device_id:
        raise _auth_failed(
            db,
            device_id=path_device_id,
            source_ip=source_ip,
            reason="device_mismatch",
        )
    if device is None:
        raise _auth_failed(
            db,
            device_id=path_device_id,
            source_ip=source_ip,
            reason="unknown_device",
        )
    if credential is None:
        raise _auth_failed(
            db,
            device_id=path_device_id,
            source_ip=source_ip,
            reason="no_active_credential",
        )
    if device.status != "active":
        raise _auth_failed(
            db,
            device_id=path_device_id,
            source_ip=source_ip,
            reason="device_inactive",
        )
    if not valid_secret:
        raise _auth_failed(
            db,
            device_id=path_device_id,
            source_ip=source_ip,
            reason="bad_secret",
        )
    return device, credential


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _clamp(value: float, low: float, high: float) -> float:
    return max(low, min(high, value))


def _apply_calibration(
    raw: float | None,
    *,
    slope: float,
    offset: float,
    low: float,
    high: float,
) -> float | None:
    if raw is None:
        return None
    return round(_clamp(raw * slope + offset, low, high), 4)


def _accessible_device(db: Session, actor: User, device_id: str) -> Device:
    device = device_repo.get_device_by_public_id(db, device_id)
    if device is None:
        raise AppError(404, "not_found")
    device_service.ensure_device_access(db, actor, device)
    return device


def _validate_bounds(
    moisture_min: float | None,
    moisture_max: float | None,
    ph_min: float | None,
    ph_max: float | None,
) -> None:
    if (
        moisture_min is not None
        and moisture_max is not None
        and moisture_min > moisture_max
    ):
        raise validation_error(
            "moisture_min_percent",
            "moisture_min_percent must not be greater than moisture_max_percent",
        )
    if ph_min is not None and ph_max is not None and ph_min > ph_max:
        raise validation_error("ph_min", "ph_min must not be greater than ph_max")


def ensure_crop_profiles(db: Session) -> None:
    """Seed the seven approved crop profiles when they do not exist yet.

    The Alembic migration seeds them for real databases; tests create tables
    with metadata and call this helper, matching how M01 seeds roles.
    """
    existing = {
        row.crop_code for row in soil_repo.list_crop_profiles(db)
    }
    for crop_code, crop_name in CROP_PROFILES:
        if crop_code not in existing:
            db.add(CropSoilProfile(crop_code=crop_code, crop_name=crop_name))
    db.flush()


def _threshold_configured(row: SoilThreshold | CropSoilProfile | None) -> bool:
    if row is None:
        return False
    return any(getattr(row, field) is not None for field in _THRESHOLD_FIELDS)


# ---------------------------------------------------------------------------
# Telemetry ingest (FR-M04-01, FR-M04-03)
# ---------------------------------------------------------------------------


def process_soil_telemetry(
    db: Session,
    *,
    device_id: str,
    header_device_id: str | None,
    device_secret: str | None,
    schema_version: str,
    message_id: str,
    device_timestamp: datetime,
    source: str,
    soil_moisture_percent: float | None,
    soil_ph: float | None,
    source_ip: str | None = None,
) -> SoilTelemetryResponse:
    settings = get_settings()
    enforce_device_auth_rate_limit(source_ip)
    enforce_soil_ingest_rate_limit(device_id, source_ip)
    now = utcnow()
    device, credential = _authenticate_device(
        db,
        path_device_id=device_id,
        header_device_id=header_device_id,
        device_secret=device_secret,
        source_ip=source_ip,
    )

    if schema_version != SOIL_SCHEMA_VERSION:
        raise validation_error("schema_version", "Unsupported schema version")
    if soil_moisture_percent is None and soil_ph is None:
        raise validation_error(
            "soil_moisture_percent",
            "At least one of soil_moisture_percent or soil_ph is required",
        )
    if soil_moisture_percent is not None and not (
        0.0 <= soil_moisture_percent <= 100.0
    ):
        raise validation_error(
            "soil_moisture_percent",
            "Soil moisture must be between 0 and 100 percent",
        )
    if soil_ph is not None and not (0.0 <= soil_ph <= 14.0):
        raise validation_error("soil_ph", "Soil pH must be between 0 and 14")
    recorded_at = ensure_utc(device_timestamp)
    if recorded_at is None:
        raise validation_error("ts", "Timestamp is required")
    skew = abs((now - recorded_at).total_seconds())
    if skew > settings.heartbeat_max_clock_skew_seconds:
        raise validation_error(
            "ts", "Device timestamp is outside the allowed clock skew"
        )

    # Source labels are fixed by device type (AR-08 / SEC-344): a simulator
    # never sends measured data and a rover never sends simulated data.
    if device.device_type == "simulator" and source != "simulated":
        raise validation_error(
            "source", "Simulator devices must send source 'simulated'"
        )
    if device.device_type == "rover" and source != "measured":
        raise validation_error("source", "Rover devices must send source 'measured'")

    calibration = soil_repo.get_latest_calibration(db, device.id)
    moisture_calibrated = None
    ph_calibrated = None
    if calibration is not None:
        moisture_calibrated = _apply_calibration(
            soil_moisture_percent,
            slope=calibration.moisture_slope,
            offset=calibration.moisture_offset,
            low=0.0,
            high=100.0,
        )
        ph_calibrated = _apply_calibration(
            soil_ph,
            slope=calibration.ph_slope,
            offset=calibration.ph_offset,
            low=0.0,
            high=14.0,
        )

    reading = SoilReading(
        device_id=device.id,
        message_id=message_id,
        schema_version=schema_version,
        recorded_at=recorded_at,
        received_at=now,
        source=source,
        soil_moisture_raw=soil_moisture_percent,
        soil_ph_raw=soil_ph,
        soil_moisture_calibrated=moisture_calibrated,
        soil_ph_calibrated=ph_calibrated,
        calibration_id=calibration.id if calibration is not None else None,
    )
    public_device_id = device.device_id
    try:
        soil_repo.add_reading(db, reading)
    except IntegrityError:
        db.rollback()
        audit_service.record_event(
            db,
            "soil_telemetry_replayed",
            ip_address=source_ip,
            metadata={"device_id": public_device_id, "message_id": message_id},
        )
        db.commit()
        raise AppError(409, "replay_detected")

    device.last_seen_at = now
    if source_ip:
        device.last_ip = source_ip[:64]
    credential.last_used_at = now
    db.commit()
    db.refresh(reading)
    try:
        from app.core.location_events import publish_location_event

        assoc = device_repo.get_active_association_for_device(db, device.id)
        position = location_repo.get_sensor_position(db, device.id)
        publish_location_event(
            {
                "type": "soil.updated",
                "device_id": public_device_id,
                "recorded_at": ensure_utc(reading.recorded_at).isoformat(),
                "received_at": ensure_utc(reading.received_at).isoformat(),
                "source": reading.source,
                "soil_moisture_raw": reading.soil_moisture_raw,
                "soil_ph_raw": reading.soil_ph_raw,
                "soil_moisture_calibrated": reading.soil_moisture_calibrated,
                "soil_ph_calibrated": reading.soil_ph_calibrated,
            },
            robot_id=assoc.robot_id if assoc is not None else None,
            farm_owner_user_id=(
                location_repo.get_farm_boundary(db, position.farm_boundary_id).user_id
                if position is not None
                and position.farm_boundary_id is not None
                and location_repo.get_farm_boundary(db, position.farm_boundary_id) is not None
                else None
            ),
            farm_id=position.farm_boundary_id if position is not None else None,
        )
    except Exception as exc:
        import logging

        logging.getLogger("farmtwin.m04").debug("soil_event_publish_failed: %s", exc)
    return SoilTelemetryResponse(
        accepted=True,
        device_id=public_device_id,
        message_id=reading.message_id,
        schema_version=reading.schema_version,
        recorded_at=reading.recorded_at,
        received_at=reading.received_at,
        source=reading.source,
        soil_moisture_raw=reading.soil_moisture_raw,
        soil_ph_raw=reading.soil_ph_raw,
        soil_moisture_calibrated=reading.soil_moisture_calibrated,
        soil_ph_calibrated=reading.soil_ph_calibrated,
        calibration_date=(
            calibration.calibrated_at if calibration is not None else None
        ),
    )


# ---------------------------------------------------------------------------
# Latest readings and history (FR-M04-02, FR-M04-05)
# ---------------------------------------------------------------------------


def freshness_for(
    device: Device,
    reading: SoilReading | None,
    *,
    now: datetime,
    stale_timeout_seconds: int,
) -> tuple[int | None, str]:
    if device.status != "active":
        age = None
        if reading is not None:
            age = max(
                0,
                int((now - ensure_utc(reading.received_at)).total_seconds()),
            )
        return age, "disabled"
    if reading is None:
        return None, "no_data"
    age = max(0, int((now - ensure_utc(reading.received_at)).total_seconds()))
    if age > stale_timeout_seconds:
        return age, "stale"
    return age, "fresh"


def list_latest_readings(
    db: Session,
    *,
    actor: User,
    limit: int,
    offset: int,
) -> SoilLatestResponse:
    settings = get_settings()
    now = utcnow()
    stale_timeout = settings.soil_stale_timeout_seconds
    allowed = robot_service.accessible_robot_ids(db, actor)
    devices, total = soil_repo.list_devices_for_latest(
        db,
        allowed_robot_ids=allowed,
        limit=limit,
        offset=offset,
    )
    device_ids = [item.id for item in devices]
    latest = soil_repo.latest_readings_by_device(db, device_ids)
    robot_uids = soil_repo.robot_uids_by_device(db, device_ids)
    items: list[SoilLatestItem] = []
    for device in devices:
        reading = latest.get(device.id)
        age, freshness = freshness_for(
            device,
            reading,
            now=now,
            stale_timeout_seconds=stale_timeout,
        )
        robot_uid = robot_uids.get(device.id)
        calibration = reading.calibration if reading is not None else None
        items.append(
            SoilLatestItem(
                device_id=device.device_id,
                device_name=device.name,
                device_type=device.device_type,
                registration_status=device.status,
                associated_robot_uid=robot_uid,
                soil_moisture_raw=(
                    reading.soil_moisture_raw if reading is not None else None
                ),
                soil_ph_raw=reading.soil_ph_raw if reading is not None else None,
                soil_moisture_calibrated=(
                    reading.soil_moisture_calibrated if reading is not None else None
                ),
                soil_ph_calibrated=(
                    reading.soil_ph_calibrated if reading is not None else None
                ),
                calibration_configured=calibration is not None,
                calibration_date=(
                    calibration.calibrated_at if calibration is not None else None
                ),
                recorded_at=reading.recorded_at if reading is not None else None,
                received_at=reading.received_at if reading is not None else None,
                source=reading.source if reading is not None else None,
                schema_version=(
                    reading.schema_version if reading is not None else None
                ),
                age_seconds=age,
                stale=freshness == "stale",
                freshness_status=freshness,
                sensor_available=(
                    reading is not None
                    and (
                        reading.soil_moisture_raw is not None
                        or reading.soil_ph_raw is not None
                    )
                ),
            )
        )
    return SoilLatestResponse(
        generated_at=now,
        stale_timeout_seconds=stale_timeout,
        items=items,
        total=total,
        limit=limit,
        offset=offset,
    )


def latest_soil_rows_for_scope(
    db: Session,
    *,
    allowed_robot_ids: set[int] | None,
    now: datetime | None = None,
) -> list[tuple[Device, SoilReading | None, str, int | None]]:
    """Return (device, latest reading or None, freshness, age) for M03.

    The M03 soil overview shows every accessible device. A device with no
    accepted reading is reported with ``no_data`` and null values.
    """
    settings = get_settings()
    current = now or utcnow()
    stale_timeout = settings.soil_stale_timeout_seconds
    devices, _ = soil_repo.list_devices_for_latest(
        db,
        allowed_robot_ids=allowed_robot_ids,
        limit=1000,
        offset=0,
    )
    latest = soil_repo.latest_readings_by_device(db, [item.id for item in devices])
    rows: list[tuple[Device, SoilReading | None, str, int | None]] = []
    for device in devices:
        reading = latest.get(device.id)
        age, freshness = freshness_for(
            device,
            reading,
            now=current,
            stale_timeout_seconds=stale_timeout,
        )
        rows.append((device, reading, freshness, age))
    return rows


def get_device_history(
    db: Session,
    *,
    actor: User,
    device_id: str,
    recorded_from: datetime | None,
    recorded_to: datetime | None,
    limit: int,
    offset: int,
) -> SoilHistoryResponse:
    device = _accessible_device(db, actor, device_id)
    from_utc = ensure_utc(recorded_from)
    to_utc = ensure_utc(recorded_to)
    if from_utc is not None and to_utc is not None and from_utc > to_utc:
        raise validation_error("from", "'from' must not be after 'to'")
    items, total = soil_repo.list_device_readings(
        db,
        device.id,
        limit=limit,
        offset=offset,
        recorded_from=from_utc,
        recorded_to=to_utc,
    )
    return SoilHistoryResponse(
        generated_at=utcnow(),
        device_id=device.device_id,
        items=[
            SoilReadingItem(
                message_id=item.message_id,
                device_id=device.device_id,
                schema_version=item.schema_version,
                recorded_at=item.recorded_at,
                received_at=item.received_at,
                source=item.source,
                soil_moisture_raw=item.soil_moisture_raw,
                soil_ph_raw=item.soil_ph_raw,
                soil_moisture_calibrated=item.soil_moisture_calibrated,
                soil_ph_calibrated=item.soil_ph_calibrated,
                calibration_date=(
                    item.calibration.calibrated_at
                    if item.calibration is not None
                    else None
                ),
            )
            for item in items
        ],
        total=total,
        limit=limit,
        offset=offset,
    )


# ---------------------------------------------------------------------------
# Calibration (FR-M04-03)
# ---------------------------------------------------------------------------


def _to_calibration_response(
    device: Device, calibration: SoilCalibration | None
) -> SoilCalibrationResponse:
    if calibration is None:
        return SoilCalibrationResponse(
            device_id=device.device_id,
            configured=False,
            moisture_slope=None,
            moisture_offset=None,
            ph_slope=None,
            ph_offset=None,
            calibrated_at=None,
            created_at=None,
        )
    return SoilCalibrationResponse(
        device_id=device.device_id,
        configured=True,
        moisture_slope=calibration.moisture_slope,
        moisture_offset=calibration.moisture_offset,
        ph_slope=calibration.ph_slope,
        ph_offset=calibration.ph_offset,
        calibrated_at=calibration.calibrated_at,
        created_at=calibration.created_at,
    )


def get_device_calibration(
    db: Session, *, actor: User, device_id: str
) -> SoilCalibrationResponse:
    device = _accessible_device(db, actor, device_id)
    calibration = soil_repo.get_latest_calibration(db, device.id)
    return _to_calibration_response(device, calibration)


def configure_calibration(
    db: Session,
    *,
    actor: User,
    device_id: str,
    moisture_slope: float,
    moisture_offset: float,
    ph_slope: float,
    ph_offset: float,
    calibrated_at: datetime,
    current_password: str | None,
    ip_address: str | None = None,
    user_agent: str | None = None,
) -> SoilCalibrationResponse:
    robot_service.require_admin_with_reauth(actor, current_password)
    device = device_repo.get_device_by_public_id(db, device_id)
    if device is None:
        raise AppError(404, "not_found")
    if moisture_slope <= 0 or ph_slope <= 0:
        raise validation_error("slope", "Calibration slopes must be positive")
    calibrated_utc = ensure_utc(calibrated_at)
    calibration = SoilCalibration(
        device_id=device.id,
        moisture_slope=moisture_slope,
        moisture_offset=moisture_offset,
        ph_slope=ph_slope,
        ph_offset=ph_offset,
        calibrated_at=calibrated_utc,
        created_by_user_id=actor.id,
    )
    soil_repo.add_calibration(db, calibration)
    audit_service.record_event(
        db,
        "soil_calibration_configured",
        actor_user_id=actor.id,
        ip_address=ip_address,
        user_agent=user_agent,
        metadata={
            "device_id": device.device_id,
            "calibrated_at": (
                calibrated_utc.isoformat() if calibrated_utc else None
            ),
        },
    )
    db.commit()
    db.refresh(calibration)
    return _to_calibration_response(device, calibration)


# ---------------------------------------------------------------------------
# Thresholds (FR-M04-04)
# ---------------------------------------------------------------------------


def _to_device_threshold_response(
    device: Device, row: SoilThreshold | None
) -> DeviceSoilThresholdResponse:
    if row is None:
        return DeviceSoilThresholdResponse(
            device_id=device.device_id,
            configured=False,
            moisture_min_percent=None,
            moisture_max_percent=None,
            ph_min=None,
            ph_max=None,
            updated_at=None,
        )
    return DeviceSoilThresholdResponse(
        device_id=device.device_id,
        configured=_threshold_configured(row),
        moisture_min_percent=row.moisture_min_percent,
        moisture_max_percent=row.moisture_max_percent,
        ph_min=row.ph_min,
        ph_max=row.ph_max,
        updated_at=row.updated_at,
    )


def _to_crop_profile_response(row: CropSoilProfile) -> CropSoilProfileResponse:
    return CropSoilProfileResponse(
        crop_code=row.crop_code,
        crop_name=row.crop_name,
        configured=_threshold_configured(row),
        moisture_min_percent=row.moisture_min_percent,
        moisture_max_percent=row.moisture_max_percent,
        ph_min=row.ph_min,
        ph_max=row.ph_max,
        updated_at=row.updated_at,
    )


def get_device_thresholds(
    db: Session, *, actor: User, device_id: str
) -> DeviceSoilThresholdResponse:
    device = _accessible_device(db, actor, device_id)
    row = soil_repo.get_device_threshold(db, device.id)
    return _to_device_threshold_response(device, row)


def update_device_thresholds(
    db: Session,
    *,
    actor: User,
    device_id: str,
    data: dict,
    current_password: str | None,
    ip_address: str | None = None,
    user_agent: str | None = None,
) -> DeviceSoilThresholdResponse:
    robot_service.require_admin_with_reauth(actor, current_password)
    device = device_repo.get_device_by_public_id(db, device_id)
    if device is None:
        raise AppError(404, "not_found")
    row = soil_repo.get_device_threshold(db, device.id)
    merged = {
        field: (
            data[field]
            if field in data
            else (getattr(row, field) if row is not None else None)
        )
        for field in _THRESHOLD_FIELDS
    }
    _validate_bounds(
        merged["moisture_min_percent"],
        merged["moisture_max_percent"],
        merged["ph_min"],
        merged["ph_max"],
    )
    changed = [
        field
        for field in _THRESHOLD_FIELDS
        if row is None
        or getattr(row, field) != merged[field]
    ]
    if row is not None and not changed:
        return _to_device_threshold_response(device, row)
    if row is None:
        row = SoilThreshold(device_id=device.id)
        for field, value in merged.items():
            setattr(row, field, value)
        row.updated_by_user_id = actor.id
        soil_repo.add_device_threshold(db, row)
    else:
        for field in changed:
            setattr(row, field, merged[field])
        row.updated_by_user_id = actor.id
    audit_service.record_event(
        db,
        "soil_device_thresholds_updated",
        actor_user_id=actor.id,
        ip_address=ip_address,
        user_agent=user_agent,
        metadata={
            "device_id": device.device_id,
            "changed_fields": sorted(changed),
        },
    )
    db.commit()
    db.refresh(row)
    return _to_device_threshold_response(device, row)


def list_crop_profiles(db: Session) -> CropSoilProfileListResponse:
    rows = soil_repo.list_crop_profiles(db)
    return CropSoilProfileListResponse(
        items=[_to_crop_profile_response(row) for row in rows],
        total=len(rows),
    )


def update_crop_thresholds(
    db: Session,
    *,
    actor: User,
    crop_code: str,
    data: dict,
    current_password: str | None,
    ip_address: str | None = None,
    user_agent: str | None = None,
) -> CropSoilProfileResponse:
    robot_service.require_admin_with_reauth(actor, current_password)
    row = soil_repo.get_crop_profile(db, crop_code)
    if row is None:
        raise AppError(404, "not_found")
    merged = {
        field: data[field] if field in data else getattr(row, field)
        for field in _THRESHOLD_FIELDS
    }
    _validate_bounds(
        merged["moisture_min_percent"],
        merged["moisture_max_percent"],
        merged["ph_min"],
        merged["ph_max"],
    )
    changed = [
        field for field in _THRESHOLD_FIELDS if getattr(row, field) != merged[field]
    ]
    if not changed:
        return _to_crop_profile_response(row)
    for field in changed:
        setattr(row, field, merged[field])
    row.updated_by_user_id = actor.id
    audit_service.record_event(
        db,
        "soil_crop_profile_updated",
        actor_user_id=actor.id,
        ip_address=ip_address,
        user_agent=user_agent,
        metadata={"crop_code": row.crop_code, "changed_fields": sorted(changed)},
    )
    db.commit()
    db.refresh(row)
    return _to_crop_profile_response(row)
