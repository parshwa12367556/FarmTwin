"""Interim in-process real-time event store shared by M07 and M11.

Until M12 MQTT is available, domain updates (location, soil, environment,
boundary, zone, sensor positions) are published to this in-memory store and
consumed by the SSE stream endpoints with strict per-user authorization
filtering and lossless sequence cursors.
"""

from __future__ import annotations

import threading
import time
from collections import deque
from typing import Any

_MAX_EVENTS = 1000
_events: deque[dict[str, Any]] = deque(maxlen=_MAX_EVENTS)
_lock = threading.Lock()
_seq = 0


def publish_location_event(
    payload: dict[str, Any],
    *,
    robot_id: int | None = None,
    farm_owner_user_id: int | None = None,
    farm_id: int | None = None,
) -> int:
    global _seq
    with _lock:
        _seq += 1
        event = {"seq": _seq, "ts": time.time(), **payload}
        if robot_id is not None:
            event["_robot_id"] = robot_id
        if farm_owner_user_id is not None:
            event["_farm_owner_user_id"] = farm_owner_user_id
        if farm_id is not None:
            event["_farm_id"] = farm_id
        _events.append(event)
        return _seq


def _strip_internal(event: dict[str, Any]) -> dict[str, Any]:
    return {k: v for k, v in event.items() if not k.startswith("_")}


def _is_authorized(
    event: dict[str, Any],
    *,
    allowed_robot_ids: set[int] | None,
    actor_user_id: int | None,
    farm_id: int | None = None,
) -> bool:
    ev_farm_id = event.get("_farm_id")
    if farm_id is not None and ev_farm_id is not None and ev_farm_id != farm_id:
        return False
    # Administrators (allowed_robot_ids is None) may observe all authorized events.
    if allowed_robot_ids is None:
        return True
    ev_robot_id = event.get("_robot_id")
    if ev_robot_id is not None and ev_robot_id in allowed_robot_ids:
        return True
    ev_owner_id = event.get("_farm_owner_user_id")
    if actor_user_id is not None and ev_owner_id is not None and ev_owner_id == actor_user_id:
        return True
    return False


def recent_events(
    since_seq: int = 0,
    allowed_robot_ids: set[int] | None = None,
    actor_user_id: int | None = None,
    farm_id: int | None = None,
) -> list[dict[str, Any]]:
    events, _cursor = recent_events_since(
        since_seq=since_seq,
        allowed_robot_ids=allowed_robot_ids,
        actor_user_id=actor_user_id,
        farm_id=farm_id,
    )
    return events


def recent_events_since(
    since_seq: int = 0,
    allowed_robot_ids: set[int] | None = None,
    actor_user_id: int | None = None,
    farm_id: int | None = None,
) -> tuple[list[dict[str, Any]], int]:
    """Return authorized events with ``seq > since_seq`` and the new cursor.

    Advancing the caller's cursor to the returned value prevents dropping
    events emitted between polling intervals while avoiding re-scanning
    filtered-out events from other users' farms or robots.
    """
    with _lock:
        new_cursor = _seq
        out: list[dict[str, Any]] = []
        for event in _events:
            seq = event.get("seq")
            if not isinstance(seq, int) or seq <= since_seq:
                # Skip malformed entries instead of failing the whole stream.
                continue
            if not _is_authorized(
                event,
                allowed_robot_ids=allowed_robot_ids,
                actor_user_id=actor_user_id,
                farm_id=farm_id,
            ):
                continue
            out.append(_strip_internal(event))
        return out, new_cursor


def latest_seq() -> int:
    with _lock:
        return _seq


def reset_events() -> None:
    global _seq
    with _lock:
        _events.clear()
        _seq = 0
