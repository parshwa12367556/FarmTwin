"""Environmental monitoring service (M05): ingest, latest, history, thresholds."""

from __future__ import annotations

from datetime import datetime

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.device_security import verify_device_secret
from app.core.exceptions import AppError, validation_error
from app.core.rate_limit import (
    enforce_device_auth_rate_limit,
    enforce_environment_ingest_rate_limit,
)
from app.database.base import ensure_utc, utcnow
from app.models.device import Device, DeviceCredential
from app.models.environment import (
    ENVIRONMENT_SCHEMA_VERSION,
    HUMIDITY_MAX_PERCENT,
    HUMIDITY_MIN_PERCENT,
    TEMPERATURE_MAX_C,
    TEMPERATURE_MIN_C,
    EnvironmentReading,
    EnvironmentThreshold,
)
from app.models.user import User
from app.repositories import device_repo, environment_repo, location_repo
from app.schemas.environment import (
    DeviceEnvironmentThresholdResponse,
    EnvironmentHistoryResponse,
    EnvironmentLatestItem,
    EnvironmentLatestResponse,
    EnvironmentReadingItem,
    EnvironmentTelemetryResponse,
)
from app.services import audit_service, device_service, robot_service

_DUMMY_SECRET_HASH = "0" * 64
_THRESHOLD_FIELDS = (
    "temperature_min_c",
    "temperature_max_c",
    "humidity_min_percent",
    "humidity_max_percent",
)


# ---------------------------------------------------------------------------
# Device authentication for telemetry ingest (same M02 credential model)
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


def _accessible_device(db: Session, actor: User, device_id: str) -> Device:
    device = device_repo.get_device_by_public_id(db, device_id)
    if device is None:
        raise AppError(404, "not_found")
    device_service.ensure_device_access(db, actor, device)
    return device


def _reject_reading(
    db: Session,
    *,
    device: Device,
    source_ip: str | None,
    field: str,
    message: str,
    reason: str,
) -> None:
    """Record the rejection (FR-M05-04) and raise a safe 422 error."""
    audit_service.record_event(
        db,
        "environment_reading_rejected",
        ip_address=source_ip,
        metadata={"device_id": device.device_id, "reason": reason},
    )
    db.commit()
    raise validation_error(field, message)


def _validate_bounds(
    temperature_min: float | None,
    temperature_max: float | None,
    humidity_min: float | None,
    humidity_max: float | None,
) -> None:
    if (
        temperature_min is not None
        and temperature_max is not None
        and temperature_min > temperature_max
    ):
        raise validation_error(
            "temperature_min_c",
            "temperature_min_c must not be greater than temperature_max_c",
        )
    if (
        humidity_min is not None
        and humidity_max is not None
        and humidity_min > humidity_max
    ):
        raise validation_error(
            "humidity_min_percent",
            "humidity_min_percent must not be greater than humidity_max_percent",
        )


def _threshold_configured(row: EnvironmentThreshold | None) -> bool:
    if row is None:
        return False
    return any(getattr(row, field) is not None for field in _THRESHOLD_FIELDS)


# ---------------------------------------------------------------------------
# Telemetry ingest (FR-M05-01, FR-M05-04)
# ---------------------------------------------------------------------------


def process_environment_telemetry(
    db: Session,
    *,
    device_id: str,
    header_device_id: str | None,
    device_secret: str | None,
    schema_version: str,
    message_id: str,
    device_timestamp: datetime,
    source: str,
    temperature_c: float | None,
    humidity_percent: float | None,
    rain_status: str | None,
    source_ip: str | None = None,
) -> EnvironmentTelemetryResponse:
    settings = get_settings()
    enforce_device_auth_rate_limit(source_ip)
    enforce_environment_ingest_rate_limit(device_id, source_ip)
    now = utcnow()
    device, credential = _authenticate_device(
        db,
        path_device_id=device_id,
        header_device_id=header_device_id,
        device_secret=device_secret,
        source_ip=source_ip,
    )

    if schema_version != ENVIRONMENT_SCHEMA_VERSION:
        _reject_reading(
            db,
            device=device,
            source_ip=source_ip,
            field="schema_version",
            message="Unsupported schema version",
            reason="schema_version",
        )
    if (
        temperature_c is None
        and humidity_percent is None
        and rain_status is None
    ):
        _reject_reading(
            db,
            device=device,
            source_ip=source_ip,
            field="temperature_c",
            message=(
                "At least one of temperature_c, humidity_percent or "
                "rain_status is required"
            ),
            reason="missing_values",
        )
    if temperature_c is not None and not (
        TEMPERATURE_MIN_C <= temperature_c <= TEMPERATURE_MAX_C
    ):
        _reject_reading(
            db,
            device=device,
            source_ip=source_ip,
            field="temperature_c",
            message="Air temperature must be between -40 and 80 degrees C",
            reason="temperature_range",
        )
    if humidity_percent is not None and not (
        HUMIDITY_MIN_PERCENT <= humidity_percent <= HUMIDITY_MAX_PERCENT
    ):
        _reject_reading(
            db,
            device=device,
            source_ip=source_ip,
            field="humidity_percent",
            message="Relative humidity must be between 0 and 100 percent",
            reason="humidity_range",
        )
    if rain_status is not None and rain_status not in ("dry", "rain"):
        _reject_reading(
            db,
            device=device,
            source_ip=source_ip,
            field="rain_status",
            message="Rain status must be 'dry' or 'rain'",
            reason="rain_status",
        )
    recorded_at = ensure_utc(device_timestamp)
    if recorded_at is None:
        _reject_reading(
            db,
            device=device,
            source_ip=source_ip,
            field="ts",
            message="Timestamp is required",
            reason="timestamp_required",
        )
    skew = abs((now - recorded_at).total_seconds())
    if skew > settings.heartbeat_max_clock_skew_seconds:
        _reject_reading(
            db,
            device=device,
            source_ip=source_ip,
            field="ts",
            message="Device timestamp is outside the allowed clock skew",
            reason="timestamp_skew",
        )

    # A simulator never sends measured data; a rover never sends simulated
    # data (same source rule as M04).
    if device.device_type == "simulator" and source != "simulated":
        _reject_reading(
            db,
            device=device,
            source_ip=source_ip,
            field="source",
            message="Simulator devices must send source 'simulated'",
            reason="source_mismatch",
        )
    if device.device_type == "rover" and source != "measured":
        _reject_reading(
            db,
            device=device,
            source_ip=source_ip,
            field="source",
            message="Rover devices must send source 'measured'",
            reason="source_mismatch",
        )
    if source not in ("measured", "simulated"):
        _reject_reading(
            db,
            device=device,
            source_ip=source_ip,
            field="source",
            message="Source must be 'measured' or 'simulated'",
            reason="source_invalid",
        )

    reading = EnvironmentReading(
        device_id=device.id,
        message_id=message_id,
        schema_version=schema_version,
        recorded_at=recorded_at,
        received_at=now,
        source=source,
        temperature_c=temperature_c,
        humidity_percent=humidity_percent,
        rain_status=rain_status,
    )
    public_device_id = device.device_id
    try:
        environment_repo.add_reading(db, reading)
    except IntegrityError:
        db.rollback()
        audit_service.record_event(
            db,
            "environment_telemetry_replayed",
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
                "type": "environment.updated",
                "device_id": public_device_id,
                "recorded_at": ensure_utc(reading.recorded_at).isoformat(),
                "received_at": ensure_utc(reading.received_at).isoformat(),
                "source": reading.source,
                "temperature_c": reading.temperature_c,
                "humidity_percent": reading.humidity_percent,
                "rain_status": reading.rain_status,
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

        logging.getLogger("farmtwin.m05").debug("environment_event_publish_failed: %s", exc)
    return EnvironmentTelemetryResponse(
        accepted=True,
        device_id=public_device_id,
        message_id=reading.message_id,
        schema_version=reading.schema_version,
        recorded_at=reading.recorded_at,
        received_at=reading.received_at,
        source=reading.source,
        temperature_c=reading.temperature_c,
        humidity_percent=reading.humidity_percent,
        rain_status=reading.rain_status,
    )


# ---------------------------------------------------------------------------
# Latest readings and history (FR-M05-02)
# ---------------------------------------------------------------------------


def freshness_for(
    device: Device,
    reading: EnvironmentReading | None,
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
) -> EnvironmentLatestResponse:
    settings = get_settings()
    now = utcnow()
    stale_timeout = settings.environment_stale_timeout_seconds
    allowed = robot_service.accessible_robot_ids(db, actor)
    devices, total = environment_repo.list_devices_for_latest(
        db,
        allowed_robot_ids=allowed,
        limit=limit,
        offset=offset,
    )
    device_ids = [item.id for item in devices]
    latest = environment_repo.latest_readings_by_device(db, device_ids)
    robot_uids = environment_repo.robot_uids_by_device(db, device_ids)
    items: list[EnvironmentLatestItem] = []
    for device in devices:
        reading = latest.get(device.id)
        age, freshness = freshness_for(
            device,
            reading,
            now=now,
            stale_timeout_seconds=stale_timeout,
        )
        items.append(
            EnvironmentLatestItem(
                device_id=device.device_id,
                device_name=device.name,
                device_type=device.device_type,
                registration_status=device.status,
                associated_robot_uid=robot_uids.get(device.id),
                temperature_c=(
                    reading.temperature_c if reading is not None else None
                ),
                humidity_percent=(
                    reading.humidity_percent if reading is not None else None
                ),
                rain_status=reading.rain_status if reading is not None else None,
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
                        reading.temperature_c is not None
                        or reading.humidity_percent is not None
                        or reading.rain_status is not None
                    )
                ),
            )
        )
    return EnvironmentLatestResponse(
        generated_at=now,
        stale_timeout_seconds=stale_timeout,
        items=items,
        total=total,
        limit=limit,
        offset=offset,
    )


def latest_environment_rows_for_scope(
    db: Session,
    *,
    allowed_robot_ids: set[int] | None,
    now: datetime | None = None,
) -> list[tuple[Device, EnvironmentReading | None, str, int | None]]:
    """Return (device, latest reading or None, freshness, age) for M03.

    The M03 environment overview shows every accessible device. A device with
    no accepted reading is reported with ``no_data`` and null values.
    """
    settings = get_settings()
    current = now or utcnow()
    stale_timeout = settings.environment_stale_timeout_seconds
    devices, _ = environment_repo.list_devices_for_latest(
        db,
        allowed_robot_ids=allowed_robot_ids,
        limit=1000,
        offset=0,
    )
    latest = environment_repo.latest_readings_by_device(
        db, [item.id for item in devices]
    )
    rows: list[tuple[Device, EnvironmentReading | None, str, int | None]] = []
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
) -> EnvironmentHistoryResponse:
    device = _accessible_device(db, actor, device_id)
    from_utc = ensure_utc(recorded_from)
    to_utc = ensure_utc(recorded_to)
    if from_utc is not None and to_utc is not None and from_utc > to_utc:
        raise validation_error("from", "'from' must not be after 'to'")
    items, total = environment_repo.list_device_readings(
        db,
        device.id,
        limit=limit,
        offset=offset,
        recorded_from=from_utc,
        recorded_to=to_utc,
    )
    return EnvironmentHistoryResponse(
        generated_at=utcnow(),
        device_id=device.device_id,
        items=[
            EnvironmentReadingItem(
                message_id=item.message_id,
                device_id=device.device_id,
                schema_version=item.schema_version,
                recorded_at=item.recorded_at,
                received_at=item.received_at,
                source=item.source,
                temperature_c=item.temperature_c,
                humidity_percent=item.humidity_percent,
                rain_status=item.rain_status,
            )
            for item in items
        ],
        total=total,
        limit=limit,
        offset=offset,
    )


# ---------------------------------------------------------------------------
# Thresholds (configuration only; alert processing belongs to M13)
# ---------------------------------------------------------------------------


def _to_threshold_response(
    device: Device, row: EnvironmentThreshold | None
) -> DeviceEnvironmentThresholdResponse:
    if row is None:
        return DeviceEnvironmentThresholdResponse(
            device_id=device.device_id,
            configured=False,
            temperature_min_c=None,
            temperature_max_c=None,
            humidity_min_percent=None,
            humidity_max_percent=None,
            updated_at=None,
        )
    return DeviceEnvironmentThresholdResponse(
        device_id=device.device_id,
        configured=_threshold_configured(row),
        temperature_min_c=row.temperature_min_c,
        temperature_max_c=row.temperature_max_c,
        humidity_min_percent=row.humidity_min_percent,
        humidity_max_percent=row.humidity_max_percent,
        updated_at=row.updated_at,
    )


def get_device_thresholds(
    db: Session, *, actor: User, device_id: str
) -> DeviceEnvironmentThresholdResponse:
    device = _accessible_device(db, actor, device_id)
    row = environment_repo.get_device_threshold(db, device.id)
    return _to_threshold_response(device, row)


def update_device_thresholds(
    db: Session,
    *,
    actor: User,
    device_id: str,
    data: dict,
    current_password: str | None,
    ip_address: str | None = None,
    user_agent: str | None = None,
) -> DeviceEnvironmentThresholdResponse:
    robot_service.require_admin_with_reauth(actor, current_password)
    device = device_repo.get_device_by_public_id(db, device_id)
    if device is None:
        raise AppError(404, "not_found")
    row = environment_repo.get_device_threshold(db, device.id)
    merged = {
        field: (
            data[field]
            if field in data
            else (getattr(row, field) if row is not None else None)
        )
        for field in _THRESHOLD_FIELDS
    }
    _validate_bounds(
        merged["temperature_min_c"],
        merged["temperature_max_c"],
        merged["humidity_min_percent"],
        merged["humidity_max_percent"],
    )
    changed = [
        field
        for field in _THRESHOLD_FIELDS
        if row is None or getattr(row, field) != merged[field]
    ]
    if row is not None and not changed:
        return _to_threshold_response(device, row)
    if row is None:
        row = EnvironmentThreshold(device_id=device.id)
        for field, value in merged.items():
            setattr(row, field, value)
        row.updated_by_user_id = actor.id
        environment_repo.add_device_threshold(db, row)
    else:
        for field in changed:
            setattr(row, field, merged[field])
        row.updated_by_user_id = actor.id
    audit_service.record_event(
        db,
        "environment_device_thresholds_updated",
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
    return _to_threshold_response(device, row)
