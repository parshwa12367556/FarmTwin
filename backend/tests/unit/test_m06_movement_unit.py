"""Unit tests for M06 Robot Movement and Control."""

from __future__ import annotations

from datetime import datetime, timezone

import pytest
from pydantic import ValidationError

from app.models.device import Device
from app.models.movement import (
    MOVEMENT_ACTIONS,
    MOVEMENT_DIRECTIONS,
    MOVEMENT_EVENT_TYPES,
    MOVEMENT_SCHEMA_VERSION,
    MOVEMENT_SOURCES,
    MOVEMENT_STATUSES,
    MovementCommand,
)
from app.models.robot import Robot
from app.schemas.movement import (
    EmergencyStopRequest,
    MovementAckRequest,
    MovementCommandRequest,
    MovementEventRequest,
    MovementStopRequest,
)
from app.services.movement_service import control_block_reasons, dispatch_status_for


def test_movement_reference_constants():
    assert MOVEMENT_SCHEMA_VERSION == "1"
    assert set(MOVEMENT_DIRECTIONS) == {"forward", "backward", "left", "right"}
    assert set(MOVEMENT_ACTIONS) == {"forward", "backward", "left", "right", "stop", "emergency_stop"}
    assert "accepted" in MOVEMENT_STATUSES and "completed" in MOVEMENT_STATUSES
    assert set(MOVEMENT_EVENT_TYPES) == {"obstacle_stop", "obstacle_clear"}
    assert set(MOVEMENT_SOURCES) == {"measured", "simulated"}


def test_movement_schemas_validate_input():
    valid = MovementCommandRequest(action="forward", speed_percent=50, duration_seconds=5)
    assert valid.action == "forward"
    assert valid.speed_percent == 50

    invalid = [
        {"action": "spin", "speed_percent": 10, "duration_seconds": 1},
        {"action": "forward", "speed_percent": 0, "duration_seconds": 1},
        {"action": "forward", "speed_percent": 101, "duration_seconds": 1},
        {"action": "forward", "speed_percent": 10, "duration_seconds": 0},
        {"action": "forward", "speed_percent": 10, "duration_seconds": 301},
        {"action": "forward", "speed_percent": 10, "duration_seconds": 1, "extra": "x"},
    ]
    for payload in invalid:
        with pytest.raises(ValidationError):
            MovementCommandRequest(**payload)

    # strict: stop request allows null request_id
    stop = MovementStopRequest()
    assert stop.request_id is None

    # emergency stop reason max length
    with pytest.raises(ValidationError):
        EmergencyStopRequest(reason="x" * 201)

    # ack requires reason for rejected/failed
    with pytest.raises(ValidationError):
        MovementAckRequest(
            schema_version="1",
            msg_id="msg-ack-00000001",
            ts=datetime.now(timezone.utc).isoformat(),
            status="rejected",
        )
    ack_ok = MovementAckRequest(
        schema_version="1",
        msg_id="msg-ack-00000001",
        ts=datetime.now(timezone.utc).isoformat(),
        status="rejected",
        reason="no",
    )
    assert ack_ok.status == "rejected"

    # event validation
    ev = MovementEventRequest(
        schema_version="1",
        msg_id="msg-ev-00000001",
        ts=datetime.now(timezone.utc).isoformat(),
        source="measured",
        event_type="obstacle_stop",
    )
    assert ev.event_type == "obstacle_stop"
    with pytest.raises(ValidationError):
        MovementEventRequest(
            schema_version="1",
            msg_id="msg-ev-00000001",
            ts=datetime.now(timezone.utc).isoformat(),
            source="measured",
            event_type="bogus",
        )


def test_control_block_reasons():
    robot = Robot(robot_uid="rb-unit", name="Unit", status="active", operational_status="ready")
    device = Device(device_id="dev-unit", name="Unit", status="active")
    # online False
    reasons = control_block_reasons(robot, device, None, online=False)
    assert "device_offline" in reasons
    # emergency stop state
    from app.models.movement import RobotControlState

    state = RobotControlState(robot_id=1, emergency_stop_active=True, obstacle_stop_active=False)
    reasons2 = control_block_reasons(robot, device, state, online=True)
    assert "emergency_stop_active" in reasons2
    # no association
    reasons3 = control_block_reasons(None, device, None, online=True)
    assert reasons3 == ["device_not_associated"]
    # robot inactive
    robot2 = Robot(robot_uid="rb2", name="R2", status="inactive", operational_status="ready")
    r4 = control_block_reasons(robot2, device, None, online=True)
    assert "robot_inactive" in r4
    # maintenance
    robot3 = Robot(robot_uid="rb3", name="R3", status="active", operational_status="maintenance")
    r5 = control_block_reasons(robot3, device, None, online=True)
    assert "robot_maintenance" in r5
    # device inactive
    dev2 = Device(device_id="dev2", name="D2", status="inactive")
    r6 = control_block_reasons(robot, dev2, None, online=True)
    assert "device_inactive" in r6


def test_dispatch_status_for():
    now = datetime.now(timezone.utc)
    cmd = MovementCommand(
        command_id="cmd-dispatch",
        robot_id=1,
        device_id=1,
        action="stop",
        status="accepted",
        transport_name="not_integrated",
        expires_at=now,
    )
    assert dispatch_status_for(cmd) == "not_integrated"
    cmd2 = MovementCommand(
        command_id="cmd-dispatch2",
        robot_id=1,
        device_id=1,
        action="stop",
        status="failed",
        reason="transport_error",
        transport_name="x",
        expires_at=now,
    )
    assert dispatch_status_for(cmd2) == "failed"
