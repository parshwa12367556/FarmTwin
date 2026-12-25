"""Security tests for headers, proxy-header trust and chunked body limits."""

from __future__ import annotations

from fastapi.testclient import TestClient
from starlette.requests import Request

from app.core.config import get_settings
from app.core.cookies import client_ip_from_request
from app.main import app as fastapi_app


def _request(peer: str, headers: dict[str, str]) -> Request:
    raw_headers = [
        (key.lower().encode("latin-1"), value.encode("latin-1"))
        for key, value in headers.items()
    ]
    return Request(
        {
            "type": "http",
            "method": "GET",
            "path": "/",
            "headers": raw_headers,
            "client": (peer, 1234),
            "server": ("testserver", 80),
            "scheme": "http",
            "query_string": b"",
        }
    )


def test_client_ip_ignores_spoofed_forwarded_header(monkeypatch):
    spoofed = _request("203.0.113.9", {"x-forwarded-for": "198.51.100.7"})
    assert client_ip_from_request(spoofed) == "203.0.113.9"

    real = get_settings()
    trusted = real.model_copy(
        update={"trusted_proxy_ips": "10.0.0.1,10.0.0.2"}
    )
    monkeypatch.setattr("app.core.cookies.get_settings", lambda: trusted)
    proxied = _request(
        "10.0.0.1", {"x-forwarded-for": "198.51.100.7, 10.0.0.2"}
    )
    assert client_ip_from_request(proxied) == "198.51.100.7"
    # A direct client that is not a trusted proxy still cannot spoof the IP.
    direct = _request("203.0.113.9", {"x-forwarded-for": "198.51.100.7"})
    assert client_ip_from_request(direct) == "203.0.113.9"


def test_security_headers_include_csp_and_hsts(client):
    response = client.get("/api/v1/auth/me")
    assert response.status_code == 401
    assert response.headers["x-content-type-options"] == "nosniff"
    assert response.headers["x-frame-options"] == "DENY"
    assert response.headers["referrer-policy"] == "no-referrer"
    assert response.headers["cache-control"] == "no-store"
    assert response.headers["cross-origin-opener-policy"] == "same-origin"
    csp = response.headers["content-security-policy"]
    assert "default-src 'none'" in csp
    assert "frame-ancestors 'none'" in csp
    # HSTS is not sent over plain HTTP in the test environment.
    assert "strict-transport-security" not in response.headers

    with TestClient(fastapi_app, base_url="https://testserver") as https_client:
        https_response = https_client.get("/api/v1/auth/me")
        assert https_response.status_code == 401
        assert (
            https_response.headers["strict-transport-security"]
            == "max-age=31536000; includeSubDomains"
        )
        assert "default-src 'none'" in https_response.headers[
            "content-security-policy"
        ]


def test_login_rate_limit_ignores_spoofed_forwarded_for(client, seed_users):
    # Different usernames avoid account lockout, so only the IP rate limit
    # applies. Changing X-Forwarded-For must not create a new bucket.
    for index in range(10):
        response = client.post(
            "/api/v1/auth/login",
            headers={"X-Forwarded-For": f"198.51.100.{index + 1}"},
            json={"username": f"unknown{index}", "password": "WrongPass!2026"},
        )
        assert response.status_code == 401, response.text
    limited = client.post(
        "/api/v1/auth/login",
        headers={"X-Forwarded-For": "198.51.100.200"},
        json={"username": "unknown-last", "password": "WrongPass!2026"},
    )
    assert limited.status_code == 429
    assert limited.json()["error"] == "rate_limited"


def test_chunked_body_without_content_length_is_limited(client):
    def body():
        for _ in range(40):
            yield b"A" * 1024

    response = client.post(
        "/api/v1/auth/login",
        headers={"Content-Type": "application/json"},
        content=body(),
    )
    assert response.status_code == 413
    assert response.json() == {"error": "payload_too_large"}
