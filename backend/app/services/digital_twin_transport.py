"""M11 Digital Twin real-time transport boundary (interim SSE; M12 MQTT pending).

Centralizes transport status reporting and event subscription access so M12
MQTT can later replace the interim in-process event store without altering
Digital Twin API contracts or frontend consumers.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from app.core.location_events import latest_seq, recent_events_since


@dataclass(frozen=True)
class TransportDescriptor:
    mode: str
    protocol: str
    mqtt_integrated: bool
    production_realtime: bool
    status_label: str
    note: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "mode": self.mode,
            "protocol": self.protocol,
            "mqtt_integrated": self.mqtt_integrated,
            "production_realtime": self.production_realtime,
            "status_label": self.status_label,
            "note": self.note,
        }


def current_transport() -> TransportDescriptor:
    return TransportDescriptor(
        mode="interim_sse",
        protocol="text/event-stream",
        mqtt_integrated=False,
        production_realtime=False,
        status_label="interim_sse",
        note=(
            "Using interim M07 in-process SSE event stream. "
            "M12 MQTT broker integration is not implemented yet."
        ),
    )


def current_cursor() -> int:
    return latest_seq()


def poll_events(
    *,
    since_seq: int,
    allowed_robot_ids: set[int] | None,
    actor_user_id: int | None,
    farm_id: int | None = None,
) -> tuple[list[dict[str, Any]], int]:
    return recent_events_since(
        since_seq=since_seq,
        allowed_robot_ids=allowed_robot_ids,
        actor_user_id=actor_user_id,
        farm_id=farm_id,
    )
