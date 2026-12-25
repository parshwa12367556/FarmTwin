"""Small helpers shared by M01 services."""

from __future__ import annotations

from app.core.config import get_settings


def client_ip_from_request(request) -> str | None:
    """Return the client IP without trusting spoofable proxy headers.

    ``X-Forwarded-For`` is used only when the direct peer is in the configured
    trusted proxy list. In that case the rightmost untrusted hop is taken.
    Otherwise the socket peer address is used, so a caller cannot change its
    rate-limit or audit bucket by editing the header (SEC-331).
    """
    if request is None:
        return None
    peer = request.client.host if request.client else None
    settings = get_settings()
    trusted = set(settings.trusted_proxy_ip_list)
    if peer and peer in trusted:
        forwarded = request.headers.get("x-forwarded-for")
        if forwarded:
            hops = [hop.strip() for hop in forwarded.split(",") if hop.strip()]
            for hop in reversed(hops):
                if hop not in trusted:
                    return hop[:64] or None
    return peer[:64] if peer else None


def user_agent_from_request(request) -> str | None:
    if request is None:
        return None
    value = request.headers.get("user-agent")
    return value[:255] if value else None
