"""In-process application event bus for M07 location updates.

This is an INTERIM transport until M12 MQTT integration is completed.
Events are delivered to authenticated subscribers over Server-Sent Events (SSE).
"""

from __future__ import annotations

import asyncio
import json
from typing import Any, AsyncGenerator


class EventBus:
    def __init__(self) -> None:
        self._subscribers: dict[str, set[asyncio.Queue]] = {}

    async def subscribe(self, topic: str) -> asyncio.Queue:
        q: asyncio.Queue = asyncio.Queue(maxsize=100)
        self._subscribers.setdefault(topic, set()).add(q)
        return q

    def unsubscribe(self, topic: str, q: asyncio.Queue) -> None:
        subs = self._subscribers.get(topic)
        if subs is not None:
            subs.discard(q)
            if not subs:
                del self._subscribers[topic]

    async def publish(self, topic: str, payload: dict[str, Any]) -> None:
        subs = self._subscribers.get(topic, set())
        for q in list(subs):
            try:
                q.put_nowait(payload)
            except asyncio.QueueFull:
                pass

    async def stream(self, topic: str) -> AsyncGenerator[str, None]:
        q = await self.subscribe(topic)
        try:
            while True:
                try:
                    msg = await asyncio.wait_for(q.get(), timeout=15.0)
                    yield f"data: {json.dumps(msg)}\n\n"
                except asyncio.TimeoutError:
                    yield ": keepalive\n\n"
        finally:
            self.unsubscribe(topic, q)


# Singleton
event_bus = EventBus()


def location_topic(user_id: int) -> str:
    return f"location:{user_id}"


def global_location_topic() -> str:
    return "location:all"
PYEOF
echo done