"""Unit tests for M11 Digital Twin helpers and the interim realtime transport."""

from __future__ import annotations

import time
from datetime import datetime, timedelta, timezone

from app.core.location_events import (
    latest_seq,
    publish_location_event,
    recent_events,
    recent_events_since,
    reset_events,
)
from app.models.device import Device
from app.models.robot import Robot
from app.schemas.digital_twin import (
    RealtimeTransportInfo,
    TwinGpsPosition,
    TwinRobotSubsystems,
    TwinSensorItem,
)
from app.services import digital_twin_transport
from app.services.digital_twin_service import (
    _polygon_centroid,
    _robot_connection_status,
    _sensor_connection_status,
    _worst_freshness,
)
from app.schemas.digital_twin import TwinReadingField


def _robot(**overrides) -> Robot:
    values = {
        "id": 1,
        "robot_uid": "rb-test-0001",
        "name": "Test Rover",
        "status": "active",
        "operational_status": "active",
    }
    values.update(overrides)
    return Robot(**values)


def _device(**overrides) -> Device:
    values = {
        "id": 1,
        "device_id": "dev-test-0001",
        "name": "Test Node",
        "device_type": "rover",
        "status": "active",
        "last_seen_at": datetime.now(timezone.utc),
    }
    values.update(overrides)
    return Device(**values)


# ---------------------------------------------------------------------------
# Transport honesty
# ---------------------------------------------------------------------------


def test_transport_descriptor_is_honest_about_mqtt():
    descriptor = digital_twin_transport.current_transport()
    payload = descriptor.to_dict()
    assert payload["mode"] == "interim_sse"
    assert payload["protocol"] == "text/event-stream"
    assert payload["mqtt_integrated"] is False
    assert payload["production_realtime"] is False
    assert payload["status_label"] == "interim_sse"
    assert "M12" in payload["note"]
    # Schema accepts the descriptor unchanged.
    RealtimeTransportInfo(**payload)


def test_cursor_advances_and_resets():
    reset_events()
    assert digital_twin_transport.current_cursor() == 0
    publish_location_event({"type": "location.updated"}, robot_id=1)
    publish_location_event({"type": "location.updated"}, robot_id=1)
    assert digital_twin_transport.current_cursor() == 2
    reset_events()
    assert digital_twin_transport.current_cursor() == 0


def test_poll_events_advances_cursor_past_filtered_events():
    reset_events()
    publish_location_event({"type": "location.updated"}, robot_id=1)
    publish_location_event({"type": "location.updated"}, robot_id=2)
    publish_location_event({"type": "location.updated"}, robot_id=1)

    events, cursor = digital_twin_transport.poll_events(
        since_seq=0, allowed_robot_ids={1}, actor_user_id=None
    )
    assert [e["seq"] for e in events] == [1, 3]
    assert cursor == 3

    follow_up, cursor2 = digital_twin_transport.poll_events(
        since_seq=cursor, allowed_robot_ids={1}, actor_user_id=None
    )
    assert follow_up == []
    assert cursor2 == 3


def test_owner_scoped_events_only_reach_the_owner():
    reset_events()
    publish_location_event(
        {"type": "boundary.updated", "farm_id": 9}, farm_owner_user_id=10
    )
    events_for_owner, _ = digital_twin_transport.poll_events(
        since_seq=0, allowed_robot_ids=set(), actor_user_id=10
    )
    assert [e["type"] for e in events_for_owner] == ["boundary.updated"]
    events_for_other, _ = digital_twin_transport.poll_events(
        since_seq=0, allowed_robot_ids=set(), actor_user_id=11
    )
    assert events_for_other == []


def test_admin_scope_sees_events_without_robot_id():
    reset_events()
    publish_location_event({"type": "boundary.updated"}, farm_owner_user_id=5)
    events, _ = digital_twin_transport.poll_events(
        since_seq=0, allowed_robot_ids=None, actor_user_id=None
    )
    assert len(events) == 1


def test_event_buffer_is_bounded():
    reset_events()
    for idx in range(1205):
        publish_location_event({"type": "location.updated"}, robot_id=1)
    events, cursor = recent_events_since(since_seq=0, allowed_robot_ids={1})
    assert len(events) <= 1000
    assert cursor == 1205
    assert latest_seq() == 1205
    # Oldest events fall out of the bounded buffer but the cursor stays honest.
    assert events[-1]["seq"] == 1205
    assert events[0]["seq"] > 1
    assert recent_events(since_seq=cursor, allowed_robot_ids={1}) == []


# ---------------------------------------------------------------------------
# Freshness and connection state
# ---------------------------------------------------------------------------


def _reading(metric: str, freshness: str) -> TwinReadingField:
    return TwinReadingField(
        metric=metric,
        label=metric,
        value=1.0,
        unit="%",
        source_module="M04",
        recorded_at=datetime.now(timezone.utc),
        freshness=freshness,
    )


def test_worst_freshness_is_worst_state():
    assert _worst_freshness([], "active") == "no_data"
    assert _worst_freshness([_reading("a", "fresh")], "inactive") == "disabled"
    assert _worst_freshness([_reading("a", "fresh")], "active") == "fresh"
    assert (
        _worst_freshness([_reading("a", "fresh"), _reading("b", "stale")], "active")
        == "stale"
    )
    assert (
        _worst_freshness(
            [_reading("a", "fresh"), _reading("b", "invalid"), _reading("c", "stale")],
            "active",
        )
        == "invalid"
    )
    assert (
        _worst_freshness([_reading("a", "no_data"), _reading("b", "fresh")], "active")
        == "no_data"
    )


def test_robot_connection_state_machine():
    now = datetime.now(timezone.utc)
    timeout = 15

    assert _robot_connection_status(
        _robot(operational_status="fault"), None, None, now=now, timeout_seconds=timeout
    ) == ("fault", False)

    online_device = _device(last_seen_at=now - timedelta(seconds=3))
    assert _robot_connection_status(
        _robot(), online_device, None, now=now, timeout_seconds=timeout
    ) == ("online", True)

    stale_device = _device(last_seen_at=now - timedelta(seconds=40))
    assert _robot_connection_status(
        _robot(), stale_device, None, now=now, timeout_seconds=timeout
    ) == ("stale", False)

    offline_device = _device(last_seen_at=now - timedelta(minutes=20))
    assert _robot_connection_status(
        _robot(), offline_device, None, now=now, timeout_seconds=timeout
    ) == ("offline", False)

    assert _robot_connection_status(
        _robot(), None, None, now=now, timeout_seconds=timeout
    ) == ("unknown", False)

    assert _robot_connection_status(
        _robot(), _device(status="inactive"), None, now=now, timeout_seconds=timeout
    ) == ("offline", False)


def test_emergency_stop_is_fault_even_when_online():
    now = datetime.now(timezone.utc)

    class _ControlState:
        emergency_stop_active = True
        obstacle_stop_active = False

    status, online = _robot_connection_status(
        _robot(),
        _device(last_seen_at=now),
        _ControlState(),  # type: ignore[arg-type]
        now=now,
        timeout_seconds=15,
    )
    assert status == "fault"
    assert online is True


def test_sensor_connection_state_machine():
    now = datetime.now(timezone.utc)
    assert _sensor_connection_status(
        _device(last_seen_at=now), now=now, timeout_seconds=15
    ) == ("online", True)
    assert _sensor_connection_status(
        _device(last_seen_at=now - timedelta(seconds=30)), now=now, timeout_seconds=15
    ) == ("stale", False)
    assert _sensor_connection_status(
        _device(last_seen_at=None), now=now, timeout_seconds=15
    ) == ("unknown", False)
    assert _sensor_connection_status(
        _device(status="inactive"), now=now, timeout_seconds=15
    ) == ("offline", False)


# ---------------------------------------------------------------------------
# Geometry
# ---------------------------------------------------------------------------


def test_polygon_centroid_handles_closure_and_degenerate_rings():
    pts = [
        (13.0800, 100.9800),
        (13.0800, 100.9820),
        (13.0820, 100.9820),
        (13.0820, 100.9800),
        (13.0800, 100.9800),
    ]
    centroid = _polygon_centroid(pts)
    assert centroid is not None
    assert abs(centroid.latitude - 13.081) < 1e-6
    assert abs(centroid.longitude - 100.981) < 1e-6
    assert _polygon_centroid([(13.0, 100.0)]) is None


# ---------------------------------------------------------------------------
# Schema defaults: missing data is null, never zero
# ---------------------------------------------------------------------------


def test_subsystems_default_to_not_integrated_and_null():
    subsystems = TwinRobotSubsystems()
    assert subsystems.pump_status is None
    assert subsystems.tank_level_percent is None
    assert subsystems.flow_rate_lpm is None
    assert subsystems.battery_percent is None
    assert subsystems.solar_charging_status is None
    assert subsystems.irrigation_source_status == "not_integrated"
    assert subsystems.water_source_status == "not_integrated"
    assert subsystems.power_source_status == "not_integrated"
    assert subsystems.fault_source_status == "not_integrated"


def test_gps_position_defaults_to_unavailable():
    gps = TwinGpsPosition()
    assert gps.location_available is False
    assert gps.latitude is None
    assert gps.longitude is None
    assert gps.freshness == "no_data"
    assert gps.age_seconds is None


def test_sensor_item_defaults_have_no_position():
    item = TwinSensorItem(
        device_id="dev-x",
        device_name="X",
        device_type="rover",
        registration_status="active",
        connection_status="unknown",
        online=False,
    )
    assert item.position_available is False
    assert item.latitude is None
    assert item.longitude is None
    assert item.readings == []
    assert item.freshness == "no_data"


def test_stream_refresh_setting_is_bounded():
    from app.core.config import get_settings

    settings = get_settings()
    assert 5 <= settings.digital_twin_stream_refresh_seconds <= 3600
    assert settings.digital_twin_rate_limit_per_minute >= 1
