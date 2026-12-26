"""Audit event recording for M01 (SEC-351 / SEC-352 / SEC-354).

Metadata must contain identifiers and state changes only. Passwords, hashes,
tokens, MFA secrets and recovery codes must never be passed here.
"""

from __future__ import annotations

import json
import logging

from sqlalchemy.orm import Session

from app.models.audit import AuthAuditEvent
from app.repositories import audit_repo

logger = logging.getLogger("farmtwin.audit")

SECURITY_EVENT_TYPES = {
    "account_created",
    "account_updated",
    "account_status_changed",
    "account_deleted",
    "login_success",
    "login_failed",
    "login_locked",
    "logout",
    "token_refreshed",
    "session_revoked",
    "password_changed",
    "password_reset_requested",
    "password_reset_completed",
    "mfa_enrollment_started",
    "mfa_enabled",
    "mfa_disabled",
    "mfa_disable_failed",
    "role_assigned",
    "role_created",
    "role_updated",
    "role_permissions_updated",
    # M02 Robot and Device Management
    "robot_registered",
    "robot_updated",
    "robot_status_changed",
    "robot_operational_status_changed",
    "robot_user_assigned",
    "robot_user_removed",
    "device_registered",
    "device_updated",
    "device_status_changed",
    "device_associated",
    "device_replaced",
    "device_association_released",
    "device_credential_rotated",
    "device_credential_revoked",
    "device_auth_failed",
    "device_heartbeat_replayed",
    # M04 Soil Monitoring
    "soil_telemetry_replayed",
    "soil_calibration_configured",
    "soil_device_thresholds_updated",
    "soil_crop_profile_updated",
    # M05 Environmental Monitoring
    "environment_reading_rejected",
    "environment_telemetry_replayed",
    "environment_device_thresholds_updated",
    # M06 Robot Movement and Control
    "movement_command_rejected",
    "movement_command_accepted",
    "movement_command_dispatched",
    "movement_command_failed",
    "movement_stop_queued",
    "movement_command_timed_out",
    "movement_command_cancelled",
    "movement_command_stopped_safety",
    "movement_emergency_stop_activated",
    "movement_emergency_stop_reset",
    "movement_ack_rejected",
    "movement_command_acknowledged",
    "movement_command_completed",
    "movement_command_device_rejected",
    "movement_ack_replayed",
    "movement_event_rejected",
    "movement_event_replayed",
    "movement_obstacle_stop",
    "movement_obstacle_cleared",
    # M07 GPS Tracking and Farm Mapping
    "farm_boundary_created",
    "farm_boundary_updated",
    "farm_boundary_verified",
    "farm_boundary_deleted",
    "farm_zone_created",
    "farm_zone_updated",
    "farm_zone_deactivated",
    "robot_location_ingested",
    "robot_location_replayed",
    "robot_location_out_of_order",
    "sensor_position_upserted",
}


def record_event(
    db: Session,
    event_type: str,
    *,
    actor_user_id: int | None = None,
    target_user_id: int | None = None,
    username: str | None = None,
    ip_address: str | None = None,
    user_agent: str | None = None,
    metadata: dict | None = None,
) -> AuthAuditEvent:
    if event_type not in SECURITY_EVENT_TYPES:
        raise ValueError(f"Unknown audit event type: {event_type}")
    event = AuthAuditEvent(
        event_type=event_type,
        actor_user_id=actor_user_id,
        target_user_id=target_user_id,
        username=(username[:50] if username else None),
        ip_address=(ip_address[:64] if ip_address else None),
        user_agent=(user_agent[:255] if user_agent else None),
        metadata_json=json.dumps(metadata, separators=(",", ":"), default=str)
        if metadata
        else None,
    )
    audit_repo.add_event(db, event)
    logger.info(
        "security_event=%s actor=%s target=%s", event_type, actor_user_id, target_user_id
    )
    return event
