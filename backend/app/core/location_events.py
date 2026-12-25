"""Interim in-process location event store for M07.

Until M12 MQTT is available, location updates are published to this
in-memory store and consumed by the SSE stream endpoint.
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


def publish_location_event(payload: dict[str, Any]) -> int:
    global _seq
    with _lock:
        _seq += 1
        event = {"seq": _seq, "ts": time.time(), **payload}
        _events.append(event)
        return _seq


def recent_events(since_seq: int = 0) -> list[dict[str, Any]]:
    with _lock:
        return [e for e in _events if e["seq"] > since_seq]


def latest_seq() -> int:
    with _lock:
        return _seq
