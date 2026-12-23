"""Device authentication, heartbeat processing and connectivity service (M02.D/F)."""

from __future__ import annotations

from datetime import datetime

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.device_security import verify_device_secret
from app.core.exceptions import AppError, validation_error
from app.core.rate_limit import (
    enforce_device_auth_rate_limit,
    enforce_heartbeat_rate_limit,
)
from app.database.base import ensure_utc, utcnow
from app.models.device import Device, DeviceCredential, DeviceHeartbeatHistory
from app.models.user import User
from app.repositories import device_repo
from app.services import audit_service, device_service
from app.schemas.device import (
    HeartbeatHistoryItem,
    HeartbeatHistoryResponse,
    HeartbeatResponse,
)

_DUMMY_SECRET_HASH = "0" * 64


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


def _authenticate(
    db: Session,
    *,
    path_device_id: str,
    header_device_id: str | None,
    device_secret: str | None,
    source_ip: str | None,
    now: datetime,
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


def process_heartbeat(
    db: Session,
    *,
    device_id: str,
    header_device_id: str | None,
    device_secret: str | None,
    message_id: str,
    device_timestamp: datetime | None = None,
    firmware_version: str | None = None,
    source_ip: str | None = None,
) -> HeartbeatResponse:
    settings = get_settings()
    enforce_device_auth_rate_limit(source_ip)
    enforce_heartbeat_rate_limit(device_id, source_ip)
    now = utcnow()
    device, credential = _authenticate(
        db,
        path_device_id=device_id,
        header_device_id=header_device_id,
        device_secret=device_secret,
        source_ip=source_ip,
        now=now,
    )

    if device_timestamp is not None:
        skew = abs((now - ensure_utc(device_timestamp)).total_seconds())
        if skew > settings.heartbeat_max_clock_skew_seconds:
            raise validation_error(
                "device_timestamp",
                "Device timestamp is outside the allowed clock skew",
            )

    clean_firmware = firmware_version.strip() if firmware_version else None
    if clean_firmware == "":
        clean_firmware = None
    heartbeat = DeviceHeartbeatHistory(
        device_id=device.id,
        message_id=message_id,
        received_at=now,
        device_timestamp=ensure_utc(device_timestamp),
        firmware_version=clean_firmware,
        source_ip=(source_ip[:64] if source_ip else None),
    )
    try:
        device_repo.add_heartbeat(db, heartbeat)
    except IntegrityError:
        db.rollback()
        audit_service.record_event(
            db,
            "device_heartbeat_replayed",
            ip_address=source_ip,
            metadata={"device_id": device.device_id},
        )
        db.commit()
        raise AppError(409, "replay_detected")

    device.last_seen_at = now
    if source_ip:
        device.last_ip = source_ip[:64]
    if clean_firmware is not None:
        device.firmware_version = clean_firmware
    credential.last_used_at = now
    db.commit()
    db.refresh(device)
    return HeartbeatResponse(
        accepted=True,
        device_id=device.device_id,
        received_at=now,
        online=True,
        connectivity_status="online",
        last_seen_at=device.last_seen_at,
        firmware_version=device.firmware_version,
    )


def list_heartbeats(
    db: Session,
    *,
    actor: User,
    device_id: str,
    limit: int,
    offset: int,
) -> HeartbeatHistoryResponse:
    device = device_repo.get_device_by_public_id(db, device_id)
    if device is None:
        raise AppError(404, "not_found")
    device_service.ensure_device_access(db, actor, device)
    items, total = device_repo.list_heartbeats(
        db, device.id, limit=limit, offset=offset
    )
    return HeartbeatHistoryResponse(
        items=[
            HeartbeatHistoryItem(
                message_id=item.message_id,
                received_at=item.received_at,
                device_timestamp=item.device_timestamp,
                firmware_version=item.firmware_version,
            )
            for item in items
        ],
        total=total,
        limit=limit,
        offset=offset,
    )
