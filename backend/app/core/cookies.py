"""Small helpers shared by M01 services."""

from __future__ import annotations


def client_ip_from_request(request) -> str | None:
    if request is None:
        return None
    forwarded = request.headers.get("x-forwarded-for")
    if forwarded:
        return forwarded.split(",")[0].strip()[:64] or None
    if request.client:
        return request.client.host
    return None


def user_agent_from_request(request) -> str | None:
    if request is None:
        return None
    value = request.headers.get("user-agent")
    return value[:255] if value else None
