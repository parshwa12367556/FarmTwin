"""In-process sliding-window rate limiter for login attempts (SEC-331).

Single backend process owns the database and runs alone (ADR-001 / ARCH-03),
so an in-process window counter is sufficient for M01. Account-level
lockout is persisted on the user row and is the primary control.
"""

from __future__ import annotations

import os
import threading
import time
from collections import defaultdict, deque

from app.core.config import get_settings
from app.core.exceptions import AppError


class SlidingWindowRateLimiter:
    def __init__(self) -> None:
        self._events: dict[str, deque[float]] = defaultdict(deque)
        self._lock = threading.Lock()

    def check(self, key: str, limit: int, window_seconds: int = 60) -> None:
        now = time.monotonic()
        with self._lock:
            bucket = self._events[key]
            while bucket and now - bucket[0] > window_seconds:
                bucket.popleft()
            if len(bucket) >= limit:
                retry_after = max(1, int(window_seconds - (now - bucket[0])))
                raise AppError(
                    429,
                    "rate_limited",
                    headers={"Retry-After": str(retry_after)},
                )
            bucket.append(now)

    def reset(self) -> None:
        with self._lock:
            self._events.clear()


login_rate_limiter = SlidingWindowRateLimiter()
device_heartbeat_rate_limiter = SlidingWindowRateLimiter()
device_auth_rate_limiter = SlidingWindowRateLimiter()
dashboard_rate_limiter = SlidingWindowRateLimiter()
soil_ingest_rate_limiter = SlidingWindowRateLimiter()
soil_read_rate_limiter = SlidingWindowRateLimiter()
environment_ingest_rate_limiter = SlidingWindowRateLimiter()
environment_read_rate_limiter = SlidingWindowRateLimiter()
movement_user_rate_limiter = SlidingWindowRateLimiter()
movement_robot_rate_limiter = SlidingWindowRateLimiter()
movement_device_rate_limiter = SlidingWindowRateLimiter()
movement_read_rate_limiter = SlidingWindowRateLimiter()
location_ingest_rate_limiter = SlidingWindowRateLimiter()
location_read_rate_limiter = SlidingWindowRateLimiter()
digital_twin_read_rate_limiter = SlidingWindowRateLimiter()


def enforce_login_rate_limit(client_ip: str | None) -> None:
    settings = get_settings()
    key = f"login:{client_ip or 'unknown'}"
    login_rate_limiter.check(key, settings.login_rate_limit_per_minute, 60)


def enforce_device_auth_rate_limit(client_ip: str | None) -> None:
    settings = get_settings()
    key = f"device-auth:{client_ip or 'unknown'}"
    device_auth_rate_limiter.check(
        key, settings.device_auth_rate_limit_per_minute, 60
    )


def enforce_heartbeat_rate_limit(
    device_id: str, client_ip: str | None
) -> None:
    settings = get_settings()
    key = f"heartbeat:{device_id}:{client_ip or 'unknown'}"
    device_heartbeat_rate_limiter.check(
        key, settings.heartbeat_rate_limit_per_minute, 60
    )


def enforce_dashboard_rate_limit(user_id: int) -> None:
    settings = get_settings()
    key = f"dashboard:{user_id}"
    dashboard_rate_limiter.check(
        key, settings.dashboard_rate_limit_per_minute, 60
    )


def enforce_soil_ingest_rate_limit(
    device_id: str, client_ip: str | None
) -> None:
    settings = get_settings()
    key = f"soil-ingest:{device_id}:{client_ip or 'unknown'}"
    soil_ingest_rate_limiter.check(
        key, settings.soil_ingest_rate_limit_per_minute, 60
    )


def enforce_soil_read_rate_limit(user_id: int) -> None:
    settings = get_settings()
    key = f"soil-read:{user_id}"
    soil_read_rate_limiter.check(key, settings.soil_rate_limit_per_minute, 60)


def enforce_environment_ingest_rate_limit(
    device_id: str, client_ip: str | None
) -> None:
    settings = get_settings()
    key = f"environment-ingest:{device_id}:{client_ip or 'unknown'}"
    environment_ingest_rate_limiter.check(
        key, settings.environment_ingest_rate_limit_per_minute, 60
    )


def enforce_environment_read_rate_limit(user_id: int) -> None:
    settings = get_settings()
    key = f"environment-read:{user_id}"
    environment_read_rate_limiter.check(
        key, settings.environment_rate_limit_per_minute, 60
    )


def _movement_limit_from_env_or_settings(
    *env_names: str, settings_attr: str
) -> int:
    for env_name in env_names:
        value = os.environ.get(env_name)
        if value is not None:
            try:
                return int(value)
            except ValueError:
                continue
    settings = get_settings()
    attr = settings_attr
    if hasattr(settings, attr):
        return getattr(settings, attr)
    return settings.movement_rate_limit_per_minute


def enforce_movement_user_rate_limit(user_id: int) -> None:
    settings = get_settings()
    key = f"movement-user:{user_id}"
    movement_user_rate_limiter.check(
        key, settings.movement_user_rate_limit_per_minute, 60
    )


def enforce_movement_robot_rate_limit(robot_id: int) -> None:
    settings = get_settings()
    key = f"movement-robot:{robot_id}"
    movement_robot_rate_limiter.check(
        key, settings.movement_robot_rate_limit_per_minute, 60
    )


def enforce_movement_device_rate_limit(
    device_id: str, client_ip: str | None
) -> None:
    settings = get_settings()
    key = f"movement-device:{device_id}:{client_ip or 'unknown'}"
    movement_device_rate_limiter.check(
        key, settings.movement_device_rate_limit_per_minute, 60
    )


def enforce_movement_read_rate_limit(user_id: int) -> None:
    settings = get_settings()
    key = f"movement-read:{user_id}"
    movement_read_rate_limiter.check(
        key, settings.movement_read_rate_limit_per_minute, 60
    )


def enforce_location_ingest_rate_limit(
    device_id: str, client_ip: str | None
) -> None:
    settings = get_settings()
    key = f"location-ingest:{device_id}:{client_ip or 'unknown'}"
    location_ingest_rate_limiter.check(
        key, settings.location_ingest_rate_limit_per_minute, 60
    )


def enforce_location_read_rate_limit(user_id: int) -> None:
    settings = get_settings()
    key = f"location-read:{user_id}"
    location_read_rate_limiter.check(
        key, settings.location_rate_limit_per_minute, 60
    )


def enforce_digital_twin_read_rate_limit(user_id: int) -> None:
    settings = get_settings()
    key = f"digital-twin-read:{user_id}"
    digital_twin_read_rate_limiter.check(
        key, settings.digital_twin_rate_limit_per_minute, 60
    )
