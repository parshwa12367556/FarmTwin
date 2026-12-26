"""Unit tests for M07 GPS tracking and farm mapping helpers."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

import pytest

from app.core.exceptions import AppError
from app.core.location_events import (
    latest_seq,
    publish_location_event,
    recent_events,
    recent_events_since,
    reset_events,
)
from app.models.location import RobotLocation
from app.services import location_service


SQUARE = [
    (13.0800, 100.9800),
    (13.0800, 100.9810),
    (13.0810, 100.9810),
    (13.0810, 100.9800),
]


def test_validate_polygon_accepts_valid_open_and_closed():
    location_service.validate_polygon(SQUARE)
    closed = SQUARE + [SQUARE[0]]
    location_service.validate_polygon(closed)


def test_validate_polygon_rejects_too_few_and_too_many():
    with pytest.raises(AppError) as exc:
        location_service.validate_polygon(SQUARE[:3])
    assert exc.value.status_code == 422
    assert exc.value.error == "invalid_polygon"

    # Explicit closing vertex on only 3 distinct vertices (4 total) is valid?
    # A triangle has 3 distinct vertices + closing vertex = 4 points.
    tri_closed = [SQUARE[0], SQUARE[1], SQUARE[2], SQUARE[0]]
    location_service.validate_polygon(tri_closed)

    # Too many vertices.
    too_many = [(13.0 + i * 0.0001, 100.0 + (i % 2) * 0.0001) for i in range(2001)]
    with pytest.raises(AppError) as exc:
        location_service.validate_polygon(too_many)
    assert exc.value.error == "polygon_too_complex"


def test_validate_polygon_rejects_duplicates():
    # Consecutive duplicate
    dup_consec = [SQUARE[0], SQUARE[0], SQUARE[1], SQUARE[2]]
    with pytest.raises(AppError) as exc:
        location_service.validate_polygon(dup_consec)
    assert exc.value.error == "duplicate_vertex"

    # Non-consecutive duplicate (figure-eight / pinched vertex)
    dup_non_consec = [
        (0.0, 0.0),
        (0.0, 1.0),
        (1.0, 1.0),
        (0.0, 0.0),
        (1.0, 0.0),
    ]
    with pytest.raises(AppError) as exc:
        location_service.validate_polygon(dup_non_consec)
    assert exc.value.error == "duplicate_vertex"


def test_validate_polygon_rejects_self_intersection_and_collinear():
    bowtie = [
        (0.0, 0.0),
        (1.0, 1.0),
        (1.0, 0.0),
        (0.0, 1.0),
    ]
    with pytest.raises(AppError) as exc:
        location_service.validate_polygon(bowtie)
    assert exc.value.error == "self_intersecting_polygon"

    # Collinear points (zero area)
    collinear = [
        (0.0, 0.0),
        (0.0, 1.0),
        (0.0, 2.0),
        (0.0, 3.0),
    ]
    with pytest.raises(AppError) as exc:
        location_service.validate_polygon(collinear)
    assert exc.value.error in ("self_intersecting_polygon", "zero_area_polygon")


def test_calculate_area_sqm_reasonable():
    # ~0.001 deg lat (~111.1m) x ~0.001 deg lon at lat 13.08 (~108.3m) ~= 12,030 sqm
    area = location_service.calculate_area_sqm(SQUARE)
    assert 11_500 < area < 12_600
    assert location_service.calculate_area_sqm(SQUARE + [SQUARE[0]]) == pytest.approx(area)
    assert location_service.calculate_area_sqm(SQUARE[:2]) == 0.0


def test_point_in_polygon_and_polygon_within():
    assert location_service._point_in_polygon((13.0805, 100.9805), SQUARE) is True
    # Boundary vertex counts as inside
    assert location_service._point_in_polygon(SQUARE[0], SQUARE) is True
    # Edge midpoint counts as inside
    assert location_service._point_in_polygon((13.0800, 100.9805), SQUARE) is True
    # Exterior point
    assert location_service._point_in_polygon((13.0900, 100.9900), SQUARE) is False

    inner = [
        (13.0802, 100.9802),
        (13.0802, 100.9808),
        (13.0808, 100.9808),
        (13.0808, 100.9802),
    ]
    assert location_service._polygon_within(inner, SQUARE) is True
    outside = [(13.0802, 100.9802), (13.0802, 100.9900), (13.0808, 100.9900), (13.0808, 100.9802)]
    assert location_service._polygon_within(outside, SQUARE) is False


def test_freshness_for_location_handles_naive_and_aware():
    now = datetime.now(timezone.utc)
    assert location_service.freshness_for_location(None, now) == (None, "no_data")

    rl_fresh = RobotLocation(received_at=(now - timedelta(seconds=10)).replace(tzinfo=None))
    age, status = location_service.freshness_for_location(rl_fresh, now, stale_seconds=300)
    assert status == "fresh"
    assert 9 <= age <= 12

    rl_stale = RobotLocation(received_at=now - timedelta(seconds=600))
    age, status = location_service.freshness_for_location(rl_stale, now, stale_seconds=300)
    assert status == "stale"
    assert age >= 600


def test_location_events_cursor_and_robot_filtering():
    reset_events()
    start = latest_seq()
    publish_location_event({"type": "location.updated", "robot_uid": "rb-1"}, robot_id=1)
    publish_location_event({"type": "location.updated", "robot_uid": "rb-2"}, robot_id=2)
    publish_location_event({"type": "location.updated", "robot_uid": "rb-1"}, robot_id=1)

    # Admin (None) sees all three, without internal _robot_id field.
    admin_events, admin_cursor = recent_events_since(since_seq=start, allowed_robot_ids=None)
    assert [e["robot_uid"] for e in admin_events] == ["rb-1", "rb-2", "rb-1"]
    assert all("_robot_id" not in e for e in admin_events)
    assert admin_cursor == start + 3

    # User restricted to robot_id=2 sees only rb-2, cursor still advances past all 3.
    user_events, user_cursor = recent_events_since(since_seq=start, allowed_robot_ids={2})
    assert [e["robot_uid"] for e in user_events] == ["rb-2"]
    assert user_cursor == start + 3

    # Empty set sees nothing.
    none_events = recent_events(since_seq=start, allowed_robot_ids=set())
    assert none_events == []

    # Subsequent poll with returned cursor returns only new events (no drop, no duplicate).
    publish_location_event({"type": "location.updated", "robot_uid": "rb-2"}, robot_id=2)
    next_events, next_cursor = recent_events_since(since_seq=user_cursor, allowed_robot_ids={2})
    assert [e["robot_uid"] for e in next_events] == ["rb-2"]
    assert next_cursor == start + 4
    reset_events()
