"""Device management, association and credential service (M02.B / M02.C / M02.F)."""

from __future__ import annotations

import json
import re
from datetime import timedelta

from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.core.device_security import (
    generate_device_id,
    generate_device_secret,
    hash_device_secret,
)
from app.core.exceptions import AppError, validation_error
from app.database.base import ensure_utc, utcnow
from app.models.device import (
    DEVICE_STATUSES,
    Device,
    DeviceCredential,
    RobotDeviceAssociation,
)
from app.models.robot import Robot
from app.models.user import User
from app.repositories import device_repo, robot_repo
from app.services import audit_service, robot_service
from app.services.reauthentication import require_administrator
from app.schemas.device import (
    AssociationListResponse,
    AssociationResponse,
    DeviceCredentialListResponse,
    DeviceCredentialResponse,
    DeviceCredentialSecretResponse,
    DeviceListResponse,
    DeviceRegistrationResponse,
    DeviceResponse,
    DeviceStatusResponse,
)

_SECRET_KEY_PATTERN = re.compile(
    r"(?i)(password|passwd|secret|token|credential|api[_-]?key|private[_-]?key)"
)
_CONFIG_KEY_PATTERN = re.compile(r"^[A-Za-z0-9_.-]+$")


def _require_admin(actor: User, current_password: str | None) -> None:
    require_administrator(actor)
    robot_service.require_admin_with_reauth(actor, current_password)


def _clean_name(value: str) -> str:
    cleaned = value.strip()
    if not cleaned:
        raise validation_error("name", "Name must not be blank")
    return cleaned


def _clean_optional(value: str | None, max_length: int) -> str | None:
    if value is None:
        return None
    cleaned = value.strip()
    if len(cleaned) > max_length:
        raise validation_error("value", f"Value must be at most {max_length} characters")
    return cleaned or None


def _validate_configuration(value: dict | None, settings: Settings) -> str | None:
    if value is None:
        return None
    if not isinstance(value, dict):
        raise validation_error("configuration", "Configuration must be an object")

    def check(item, depth: int) -> None:
        if depth > 5:
            raise validation_error("configuration", "Configuration is nested too deeply")
        if isinstance(item, dict):
            if len(item) > 50:
                raise validation_error("configuration", "Configuration has too many keys")
            for key, nested in item.items():
                if (
                    not isinstance(key, str)
                    or len(key) > 100
                    or not _CONFIG_KEY_PATTERN.match(key)
                ):
                    raise validation_error("configuration", "Invalid configuration key")
                if _SECRET_KEY_PATTERN.search(key):
                    raise validation_error(
                        "configuration",
                        "Configuration must not contain secret fields",
                    )
                check(nested, depth + 1)
        elif isinstance(item, list):
            if len(item) > 50:
                raise validation_error("configuration", "Configuration list is too long")
            for nested in item:
                check(nested, depth + 1)
        elif isinstance(item, str):
            if len(item) > 1000:
                raise validation_error("configuration", "Configuration value is too long")
        elif isinstance(item, (int, float, bool)) or item is None:
            return
        else:
            raise validation_error("configuration", "Invalid configuration value")

    check(value, 0)
    try:
        encoded = json.dumps(value, separators=(",", ":"), ensure_ascii=False)
    except (TypeError, ValueError) as exc:
        raise validation_error("configuration", "Configuration is not valid JSON") from exc
    if len(encoded.encode("utf-8")) > settings.device_config_max_bytes:
        raise validation_error(
            "configuration",
            f"Configuration exceeds {settings.device_config_max_bytes} bytes",
        )
    return encoded


def _load_configuration(device: Device) -> dict | None:
    if not device.configuration_json:
        return None
    try:
        parsed = json.loads(device.configuration_json)
    except (TypeError, ValueError):
        return None
    return parsed if isinstance(parsed, dict) else None


def _unique_device_id(db: Session) -> str:
    for _ in range(5):
        candidate = generate_device_id()
        if not device_repo.device_id_exists(db, candidate):
            return candidate
    raise AppError(500, "internal_error")


def is_online(device: Device, settings: Settings, now=None) -> bool:
    if device.status != "active" or device.last_seen_at is None:
        return False
    current = now or utcnow()
    seen = ensure_utc(device.last_seen_at)
    return (seen or current) >= current - timedelta(seconds=settings.heartbeat_timeout_seconds)


def to_device_response(
    device: Device, settings: Settings | None = None, now=None
) -> DeviceResponse:
    cfg = settings or get_settings()
    online = is_online(device, cfg, now)
    association = device.active_association
    robot = association.robot if association else None
    return DeviceResponse(
        device_id=device.device_id,
        name=device.name,
        device_type=device.device_type,
        description=device.description,
        firmware_version=device.firmware_version,
        configuration=_load_configuration(device),
        status=device.status,
        online=online,
        connectivity_status="online" if online else "offline",
        last_seen_at=device.last_seen_at,
        robot_uid=robot.robot_uid if robot else None,
        robot_name=robot.name if robot else None,
        has_active_credential=device.active_credential is not None,
        created_at=device.created_at,
        updated_at=device.updated_at,
    )


def to_registration_response(
    device: Device, secret: str, settings: Settings | None = None
) -> DeviceRegistrationResponse:
    base = to_device_response(device, settings)
    return DeviceRegistrationResponse(
        **base.model_dump(),
        device_secret=secret,
    )


def to_status_response(device: Device, settings: Settings | None = None) -> DeviceStatusResponse:
    cfg = settings or get_settings()
    now = utcnow()
    online = is_online(device, cfg, now)
    seconds = None
    if device.last_seen_at is not None:
        seconds = max(0, int((now - ensure_utc(device.last_seen_at)).total_seconds()))
    association = device.active_association
    robot = association.robot if association else None
    return DeviceStatusResponse(
        device_id=device.device_id,
        online=online,
        connectivity_status="online" if online else "offline",
        registration_status=device.status,
        last_seen_at=device.last_seen_at,
        seconds_since_last_seen=seconds,
        heartbeat_timeout_seconds=cfg.heartbeat_timeout_seconds,
        firmware_version=device.firmware_version,
        robot_uid=robot.robot_uid if robot else None,
        robot_name=robot.name if robot else None,
    )


def to_credential_response(credential: DeviceCredential) -> DeviceCredentialResponse:
    active = credential.revoked_at is None
    return DeviceCredentialResponse(
        status="active" if active else "revoked",
        created_at=credential.created_at,
        last_used_at=credential.last_used_at,
        revoked_at=credential.revoked_at,
        revoked_reason=credential.revoked_reason,
    )


def to_association_response(association: RobotDeviceAssociation) -> AssociationResponse:
    active = association.released_at is None
    return AssociationResponse(
        robot_uid=association.robot.robot_uid,
        robot_name=association.robot.name,
        device_id=association.device.device_id,
        device_name=association.device.name,
        status="active" if active else "released",
        assigned_at=association.assigned_at,
        released_at=association.released_at,
        release_reason=association.release_reason,
    )


def ensure_device_access(db: Session, actor: User, device: Device) -> None:
    if robot_service.is_admin(actor):
        return
    association = device.active_association
    if association is None:
        raise AppError(404, "not_found")
    allowed = robot_service.accessible_robot_ids(db, actor)
    if allowed is not None and association.robot_id not in allowed:
        raise AppError(404, "not_found")


def _get_accessible_device(db: Session, actor: User, device_id: str) -> Device:
    device = device_repo.get_device_by_public_id(db, device_id)
    if device is None:
        raise AppError(404, "not_found")
    ensure_device_access(db, actor, device)
    return device


def _expire_device_relations(db: Session, device: Device) -> None:
    db.expire(device, ["associations", "credentials"])


def create_device(
    db: Session,
    *,
    actor: User,
    name: str,
    device_type: str,
    description: str | None,
    firmware_version: str | None,
    configuration: dict | None,
    robot_uid: str | None,
    current_password: str | None,
    ip_address: str | None = None,
    user_agent: str | None = None,
) -> DeviceRegistrationResponse:
    settings = get_settings()
    _require_admin(actor, current_password)
    robot: Robot | None = None
    if robot_uid is not None:
        robot = robot_repo.get_robot_by_uid(db, robot_uid)
        if robot is None:
            raise AppError(404, "not_found")
        if robot.status != "active":
            raise AppError(
                409,
                "conflict",
                errors=[{"field": "robot_uid", "message": "Robot is not active"}],
            )
    config_json = _validate_configuration(configuration, settings)
    device = Device(
        device_id=_unique_device_id(db),
        name=_clean_name(name),
        device_type=device_type,
        description=_clean_optional(description, 500),
        firmware_version=_clean_optional(firmware_version, 50),
        configuration_json=config_json,
        status="active",
        created_by_user_id=actor.id,
    )
    device_repo.add_device(db, device)
    secret = generate_device_secret()
    credential = DeviceCredential(
        device_id=device.id,
        secret_hash=hash_device_secret(secret),
        created_by_user_id=actor.id,
    )
    device_repo.add_credential(db, credential)
    association = None
    if robot is not None:
        association = RobotDeviceAssociation(
            robot_id=robot.id,
            device_id=device.id,
            assigned_by_user_id=actor.id,
        )
        device_repo.add_association(db, association)
    audit_service.record_event(
        db,
        "device_registered",
        actor_user_id=actor.id,
        ip_address=ip_address,
        user_agent=user_agent,
        metadata={
            "device_id": device.device_id,
            "device_type": device.device_type,
            "robot_uid": robot.robot_uid if robot else None,
        },
    )
    if association is not None and robot is not None:
        audit_service.record_event(
            db,
            "device_associated",
            actor_user_id=actor.id,
            ip_address=ip_address,
            user_agent=user_agent,
            metadata={"device_id": device.device_id, "robot_uid": robot.robot_uid},
        )
    db.commit()
    db.refresh(device)
    _expire_device_relations(db, device)
    return to_registration_response(device, secret, settings)


def list_devices(
    db: Session,
    *,
    actor: User,
    limit: int,
    offset: int,
    robot_uid: str | None = None,
    status: str | None = None,
    device_type: str | None = None,
    online: bool | None = None,
    search: str | None = None,
) -> DeviceListResponse:
    settings = get_settings()
    if status is not None and status not in DEVICE_STATUSES:
        raise validation_error("status", "Invalid status")
    if device_type is not None and device_type not in ("rover", "simulator"):
        raise validation_error("device_type", "Invalid device type")
    allowed = robot_service.accessible_robot_ids(db, actor)
    items, total = device_repo.list_devices(
        db,
        limit=limit,
        offset=offset,
        robot_uid=robot_uid,
        status=status,
        device_type=device_type,
        online=online,
        search=search.strip() if search else None,
        timeout_seconds=settings.heartbeat_timeout_seconds,
        allowed_robot_ids=allowed,
    )
    return DeviceListResponse(
        items=[to_device_response(item, settings) for item in items],
        total=total,
        limit=limit,
        offset=offset,
    )


def get_device(db: Session, *, actor: User, device_id: str) -> DeviceResponse:
    device = _get_accessible_device(db, actor, device_id)
    return to_device_response(device)


def update_device(
    db: Session,
    *,
    actor: User,
    device_id: str,
    data: dict,
    current_password: str | None,
    ip_address: str | None = None,
    user_agent: str | None = None,
) -> DeviceResponse:
    settings = get_settings()
    _require_admin(actor, current_password)
    device = device_repo.get_device_by_public_id(db, device_id)
    if device is None:
        raise AppError(404, "not_found")
    changed: dict[str, list] = {}
    if "name" in data:
        if data["name"] is None:
            raise validation_error("name", "Name must not be blank")
        new_name = _clean_name(data["name"])
        if device.name != new_name:
            changed["name"] = [device.name, new_name]
            device.name = new_name
    if "description" in data:
        new_description = _clean_optional(data["description"], 500)
        if device.description != new_description:
            changed["description"] = [device.description, new_description]
            device.description = new_description
    if "firmware_version" in data:
        new_firmware = _clean_optional(data["firmware_version"], 50)
        if device.firmware_version != new_firmware:
            changed["firmware_version"] = [device.firmware_version, new_firmware]
            device.firmware_version = new_firmware
    if "configuration" in data:
        new_config = _validate_configuration(data["configuration"], settings)
        if device.configuration_json != new_config:
            changed["configuration"] = ["updated", "updated"]
            device.configuration_json = new_config
    if changed:
        audit_service.record_event(
            db,
            "device_updated",
            actor_user_id=actor.id,
            ip_address=ip_address,
            user_agent=user_agent,
            metadata={
                "device_id": device.device_id,
                "changed_fields": sorted(changed.keys()),
            },
        )
        db.commit()
        db.refresh(device)
        _expire_device_relations(db, device)
    return to_device_response(device, settings)


def update_status(
    db: Session,
    *,
    actor: User,
    device_id: str,
    status: str,
    current_password: str | None,
    ip_address: str | None = None,
    user_agent: str | None = None,
) -> DeviceResponse:
    _require_admin(actor, current_password)
    if status not in DEVICE_STATUSES:
        raise validation_error("status", "Invalid status")
    device = device_repo.get_device_by_public_id(db, device_id)
    if device is None:
        raise AppError(404, "not_found")
    old_status = device.status
    if old_status == status:
        return to_device_response(device)
    now = utcnow()
    if status == "inactive":
        revoked = device_repo.revoke_active_credentials(
            db,
            device.id,
            reason="device_disabled",
            revoked_by_user_id=actor.id,
            now=now,
        )
        association = device_repo.get_active_association_for_device(db, device.id)
        if association is not None:
            device_repo.release_active_association(
                db, association, reason="device_inactive", now=now
            )
            audit_service.record_event(
                db,
                "device_association_released",
                actor_user_id=actor.id,
                ip_address=ip_address,
                user_agent=user_agent,
                metadata={
                    "device_id": device.device_id,
                    "robot_uid": association.robot.robot_uid,
                    "reason": "device_inactive",
                },
            )
        device.status = status
        audit_service.record_event(
            db,
            "device_status_changed",
            actor_user_id=actor.id,
            ip_address=ip_address,
            user_agent=user_agent,
            metadata={
                "device_id": device.device_id,
                "old_status": old_status,
                "new_status": status,
                "revoked_credentials": revoked,
            },
        )
    else:
        device.status = status
        audit_service.record_event(
            db,
            "device_status_changed",
            actor_user_id=actor.id,
            ip_address=ip_address,
            user_agent=user_agent,
            metadata={
                "device_id": device.device_id,
                "old_status": old_status,
                "new_status": status,
            },
        )
    db.commit()
    db.refresh(device)
    _expire_device_relations(db, device)
    return to_device_response(device)


def rotate_credential(
    db: Session,
    *,
    actor: User,
    device_id: str,
    current_password: str | None,
    ip_address: str | None = None,
    user_agent: str | None = None,
) -> DeviceCredentialSecretResponse:
    _require_admin(actor, current_password)
    device = device_repo.get_device_by_public_id(db, device_id)
    if device is None:
        raise AppError(404, "not_found")
    if device.status != "active":
        raise AppError(
            409,
            "conflict",
            errors=[{"field": "status", "message": "Device must be active"}],
        )
    now = utcnow()
    revoked = device_repo.revoke_active_credentials(
        db,
        device.id,
        reason="credential_rotated",
        revoked_by_user_id=actor.id,
        now=now,
    )
    secret = generate_device_secret()
    credential = DeviceCredential(
        device_id=device.id,
        secret_hash=hash_device_secret(secret),
        created_by_user_id=actor.id,
        created_at=now,
    )
    device_repo.add_credential(db, credential)
    audit_service.record_event(
        db,
        "device_credential_rotated",
        actor_user_id=actor.id,
        ip_address=ip_address,
        user_agent=user_agent,
        metadata={"device_id": device.device_id, "revoked_credentials": revoked},
    )
    db.commit()
    db.refresh(credential)
    db.expire(device, ["credentials"])
    return DeviceCredentialSecretResponse(
        device_id=device.device_id,
        device_secret=secret,
        created_at=credential.created_at,
    )


def revoke_credential(
    db: Session,
    *,
    actor: User,
    device_id: str,
    current_password: str | None,
    reason: str | None = None,
    ip_address: str | None = None,
    user_agent: str | None = None,
) -> int:
    _require_admin(actor, current_password)
    device = device_repo.get_device_by_public_id(db, device_id)
    if device is None:
        raise AppError(404, "not_found")
    count = device_repo.revoke_active_credentials(
        db,
        device.id,
        reason=(reason or "credential_revoked").strip(),
        revoked_by_user_id=actor.id,
    )
    audit_service.record_event(
        db,
        "device_credential_revoked",
        actor_user_id=actor.id,
        ip_address=ip_address,
        user_agent=user_agent,
        metadata={"device_id": device.device_id, "revoked_credentials": count},
    )
    db.commit()
    db.expire(device, ["credentials"])
    return count


def list_credentials(
    db: Session, *, actor: User, device_id: str
) -> DeviceCredentialListResponse:
    require_administrator(actor)
    device = device_repo.get_device_by_public_id(db, device_id)
    if device is None:
        raise AppError(404, "not_found")
    credentials = device_repo.list_credentials(db, device.id)
    return DeviceCredentialListResponse(
        device_id=device.device_id,
        items=[to_credential_response(item) for item in credentials],
        total=len(credentials),
    )


def get_status(db: Session, *, actor: User, device_id: str) -> DeviceStatusResponse:
    device = _get_accessible_device(db, actor, device_id)
    return to_status_response(device)


def associate_device(
    db: Session,
    *,
    actor: User,
    device_id: str,
    robot_uid: str,
    current_password: str | None,
    ip_address: str | None = None,
    user_agent: str | None = None,
) -> AssociationResponse:
    _require_admin(actor, current_password)
    device = device_repo.get_device_by_public_id(db, device_id)
    if device is None:
        raise AppError(404, "not_found")
    robot = robot_repo.get_robot_by_uid(db, robot_uid)
    if robot is None:
        raise AppError(404, "not_found")
    if device.status != "active":
        raise AppError(
            409,
            "conflict",
            errors=[{"field": "device", "message": "Device is not active"}],
        )
    if robot.status != "active":
        raise AppError(
            409,
            "conflict",
            errors=[{"field": "robot", "message": "Robot is not active"}],
        )
    existing = device_repo.get_active_association_for_device(db, device.id)
    if existing is not None:
        raise AppError(
            409,
            "conflict",
            errors=[
                {
                    "field": "device",
                    "message": "Device already has an active robot association",
                }
            ],
        )
    association = RobotDeviceAssociation(
        robot_id=robot.id,
        device_id=device.id,
        assigned_by_user_id=actor.id,
    )
    device_repo.add_association(db, association)
    audit_service.record_event(
        db,
        "device_associated",
        actor_user_id=actor.id,
        ip_address=ip_address,
        user_agent=user_agent,
        metadata={"device_id": device.device_id, "robot_uid": robot.robot_uid},
    )
    db.commit()
    db.refresh(association)
    _expire_device_relations(db, device)
    return to_association_response(association)


def release_device_association(
    db: Session,
    *,
    actor: User,
    device_id: str,
    current_password: str | None,
    reason: str | None = None,
    ip_address: str | None = None,
    user_agent: str | None = None,
) -> None:
    _require_admin(actor, current_password)
    device = device_repo.get_device_by_public_id(db, device_id)
    if device is None:
        raise AppError(404, "not_found")
    association = device_repo.get_active_association_for_device(db, device.id)
    if association is None:
        raise AppError(404, "not_found")
    release_reason = (reason or "manual_release").strip() or "manual_release"
    robot_uid = association.robot.robot_uid
    device_repo.release_active_association(db, association, reason=release_reason)
    audit_service.record_event(
        db,
        "device_association_released",
        actor_user_id=actor.id,
        ip_address=ip_address,
        user_agent=user_agent,
        metadata={
            "device_id": device.device_id,
            "robot_uid": robot_uid,
            "reason": release_reason,
        },
    )
    db.commit()
    _expire_device_relations(db, device)


def replace_device(
    db: Session,
    *,
    actor: User,
    old_device_id: str,
    new_device_id: str,
    current_password: str | None,
    ip_address: str | None = None,
    user_agent: str | None = None,
) -> AssociationResponse:
    _require_admin(actor, current_password)
    old_device = device_repo.get_device_by_public_id(db, old_device_id)
    new_device = device_repo.get_device_by_public_id(db, new_device_id)
    if old_device is None or new_device is None:
        raise AppError(404, "not_found")
    if old_device.id == new_device.id:
        raise validation_error("new_device_id", "New device must be different")
    if old_device.status != "active" or new_device.status != "active":
        raise AppError(
            409,
            "conflict",
            errors=[{"field": "device", "message": "Both devices must be active"}],
        )
    old_association = device_repo.get_active_association_for_device(db, old_device.id)
    if old_association is None:
        raise AppError(
            404,
            "not_found",
            errors=[
                {"field": "device", "message": "Device has no active association"}
            ],
        )
    robot = old_association.robot
    if robot.status != "active":
        raise AppError(
            409,
            "conflict",
            errors=[{"field": "robot", "message": "Robot is not active"}],
        )
    if device_repo.get_active_association_for_device(db, new_device.id) is not None:
        raise AppError(
            409,
            "conflict",
            errors=[
                {
                    "field": "new_device_id",
                    "message": "New device already has an active robot association",
                }
            ],
        )
    reason = f"replaced_by:{new_device.device_id}"[:100]
    device_repo.release_active_association(db, old_association, reason=reason)
    new_association = RobotDeviceAssociation(
        robot_id=robot.id,
        device_id=new_device.id,
        assigned_by_user_id=actor.id,
    )
    device_repo.add_association(db, new_association)
    audit_service.record_event(
        db,
        "device_replaced",
        actor_user_id=actor.id,
        ip_address=ip_address,
        user_agent=user_agent,
        metadata={
            "robot_uid": robot.robot_uid,
            "old_device_id": old_device.device_id,
            "new_device_id": new_device.device_id,
        },
    )
    db.commit()
    db.refresh(new_association)
    _expire_device_relations(db, old_device)
    _expire_device_relations(db, new_device)
    return to_association_response(new_association)


def list_device_associations(
    db: Session,
    *,
    actor: User,
    device_id: str,
    limit: int,
    offset: int,
) -> AssociationListResponse:
    device = _get_accessible_device(db, actor, device_id)
    items, total = device_repo.list_associations_for_device(
        db, device.id, limit=limit, offset=offset
    )
    return AssociationListResponse(
        items=[to_association_response(item) for item in items],
        total=total,
        limit=limit,
        offset=offset,
    )


def list_robot_associations(
    db: Session,
    *,
    actor: User,
    robot_uid: str,
    limit: int,
    offset: int,
) -> AssociationListResponse:
    robot = robot_repo.get_robot_by_uid(db, robot_uid)
    if robot is None:
        raise AppError(404, "not_found")
    allowed = robot_service.accessible_robot_ids(db, actor)
    if allowed is not None and robot.id not in allowed:
        raise AppError(404, "not_found")
    items, total = device_repo.list_associations_for_robot(
        db, robot.id, limit=limit, offset=offset
    )
    return AssociationListResponse(
        items=[to_association_response(item) for item in items],
        total=total,
        limit=limit,
        offset=offset,
    )
