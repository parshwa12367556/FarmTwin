"""Security tests: lockout, enumeration, escalation, tokens, exposure, MFA, CORS."""

from __future__ import annotations

import time

import jwt
import pyotp

from tests.conftest import PASSWORD, auth_headers, login


def test_brute_force_lockout_and_audit(client, seed_users, db_factory):
    first = login(client, "operatoruser", "WrongPass!2026")
    second = login(client, "operatoruser", "WrongPass!2026")
    third = login(client, "operatoruser", "WrongPass!2026")
    assert first.status_code == 401
    assert second.status_code == 401
    assert third.status_code == 429
    assert third.json()["error"] == "too_many_attempts"
    locked = login(client, "operatoruser", PASSWORD)
    assert locked.status_code == 429
    from app.models.audit import AuthAuditEvent
    from app.models.user import User
    from sqlalchemy import select

    with db_factory() as session:
        events = session.scalars(
            select(AuthAuditEvent).where(AuthAuditEvent.event_type == "login_failed")
        ).all()
        assert len(events) >= 3
        locked_events = session.scalars(
            select(AuthAuditEvent).where(AuthAuditEvent.event_type == "login_locked")
        ).all()
        assert len(locked_events) >= 1
        for event in events + locked_events:
            assert "WrongPass!2026" not in (event.metadata_json or "")
            assert "StrongPass!2026" not in (event.metadata_json or "")
        user = session.scalars(select(User).where(User.username == "operatoruser")).first()
        assert user.failed_login_attempts >= 3
        assert user.locked_until is not None


def test_login_rate_limit(client, seed_users):
    for index in range(10):
        response = client.post(
            "/api/v1/auth/login",
            json={"username": f"unknown{index}", "password": "WrongPass!2026"},
        )
        assert response.status_code == 401
    limited = client.post(
        "/api/v1/auth/login",
        json={"username": "unknownx", "password": "WrongPass!2026"},
    )
    assert limited.status_code == 429
    assert limited.json()["error"] == "rate_limited"


def test_privilege_escalation_blocked(client, seed_users):
    operator = auth_headers(login(client, "operatoruser").json()["access_token"])
    viewer = auth_headers(login(client, "vieweruser").json()["access_token"])
    admin = auth_headers(login(client, "adminuser").json()["access_token"])
    assert client.post(
        "/api/v1/users",
        headers=operator,
        json={"username": "x", "password": "StrongPass!2026", "role": "administrator"},
    ).status_code == 403
    assert client.get("/api/v1/users", headers=operator).status_code == 403
    assert client.get("/api/v1/users", headers=viewer).status_code == 403
    assert client.put(
        "/api/v1/roles/3/permissions",
        headers=operator,
        json={"permissions": ["dashboard:view"], "current_password": PASSWORD},
    ).status_code == 403
    admin_id = seed_users["administrator"]["id"]
    assert client.patch(
        f"/api/v1/users/{admin_id}",
        headers=admin,
        json={"role": "viewer", "current_password": PASSWORD},
    ).status_code == 403


def test_every_protected_route_requires_token(client, seed_users):
    protected = [
        ("get", "/api/v1/auth/me"),
        ("post", "/api/v1/auth/logout"),
        ("post", "/api/v1/auth/password/change"),
        ("get", "/api/v1/auth/sessions"),
        ("delete", "/api/v1/auth/sessions/abc"),
        ("post", "/api/v1/auth/mfa/enroll"),
        ("post", "/api/v1/auth/mfa/verify"),
        ("post", "/api/v1/auth/mfa/disable"),
        ("post", "/api/v1/users"),
        ("get", "/api/v1/users"),
        ("get", "/api/v1/users/1"),
        ("patch", "/api/v1/users/1"),
        ("patch", "/api/v1/users/1/status"),
        ("delete", "/api/v1/users/1"),
        ("get", "/api/v1/roles"),
        ("post", "/api/v1/roles"),
        ("get", "/api/v1/roles/1"),
        ("patch", "/api/v1/roles/1"),
        ("get", "/api/v1/permissions"),
        ("get", "/api/v1/roles/1/permissions"),
        ("put", "/api/v1/roles/1/permissions"),
    ]
    for method, path in protected:
        response = client.request(method.upper(), path, json={})
        assert response.status_code == 401, (method, path, response.status_code)
        assert response.json() == {"error": "unauthorized"}


def test_viewer_blocked_from_write_routes(client, seed_users):
    viewer = auth_headers(login(client, "vieweruser").json()["access_token"])
    assert client.post(
        "/api/v1/users",
        headers=viewer,
        json={"username": "newone", "password": "StrongPass!2026", "role": "viewer"},
    ).status_code == 403
    assert client.get("/api/v1/roles", headers=viewer).status_code == 403
    assert client.get("/api/v1/auth/me", headers=viewer).status_code == 200


def test_expired_tampered_and_revoked_tokens(client, seed_users):
    from app.core.config import get_settings

    settings = get_settings()
    flow = login(client, "vieweruser").json()
    token = flow["access_token"]
    claims = jwt.decode(
        token,
        settings.secret_key,
        algorithms=["HS256"],
        audience="farmtwin-api",
        issuer="farmtwin",
    )
    now = int(time.time())
    expired_claims = dict(claims)
    expired_claims["iat"] = now - 3600
    expired_claims["exp"] = now - 10
    expired = jwt.encode(expired_claims, settings.secret_key, algorithm="HS256")
    assert client.get("/api/v1/auth/me", headers=auth_headers(expired)).status_code == 401
    tampered = token[:-4] + "abcd"
    assert client.get("/api/v1/auth/me", headers=auth_headers(tampered)).status_code == 401
    assert client.get("/api/v1/auth/me", headers=auth_headers(token)).status_code == 200
    client.post("/api/v1/auth/logout", headers=auth_headers(token))
    assert client.get("/api/v1/auth/me", headers=auth_headers(token)).status_code == 401


def test_cross_user_session_access_and_idor(client, seed_users):
    viewer = login(client, "vieweruser").json()
    operator = login(client, "operatoruser").json()
    viewer_headers = auth_headers(viewer["access_token"])
    operator_sessions = client.get(
        "/api/v1/auth/sessions", headers=auth_headers(operator["access_token"])
    ).json()["items"]
    operator_session_id = operator_sessions[0]["id"]
    denied = client.delete(
        f"/api/v1/auth/sessions/{operator_session_id}", headers=viewer_headers
    )
    assert denied.status_code == 403
    # Viewer cannot read another user's account object.
    assert client.get(
        f"/api/v1/users/{seed_users['operator']['id']}", headers=viewer_headers
    ).status_code == 403
    assert client.get("/api/v1/users/999999", headers=viewer_headers).status_code == 403


def test_sensitive_information_not_exposed(client, seed_users, db_factory, caplog):
    admin = auth_headers(login(client, "adminuser").json()["access_token"])
    created = client.post(
        "/api/v1/users",
        headers=admin,
        json={
            "username": "exposureuser",
            "email": "exposure@example.com",
            "password": "StrongPass!2026",
            "role": "viewer",
        },
    )
    assert created.status_code == 201
    assert "password" not in created.json()
    assert "argon2" not in created.text
    assert "password_hash" not in created.text
    from app.models.audit import AuthAuditEvent
    from app.models.user import User
    from sqlalchemy import select

    with db_factory() as session:
        user = session.scalars(select(User).where(User.username == "exposureuser")).first()
        assert user.password_hash.startswith("$argon2id$")
        assert user.password_hash != "StrongPass!2026"
        events = session.scalars(select(AuthAuditEvent)).all()
        blob = " ".join((event.metadata_json or "") for event in events)
        assert "StrongPass!2026" not in blob
        assert "argon2" not in blob


def test_mfa_full_workflow(client, seed_users, db_factory):
    tokens = login(client, "adminuser").json()
    headers = auth_headers(tokens["access_token"])
    enroll = client.post("/api/v1/auth/mfa/enroll", headers=headers)
    assert enroll.status_code == 200
    body = enroll.json()
    secret = body["secret"]
    recovery_codes = body["recovery_codes"]
    assert len(recovery_codes) == 8
    # Not enabled until verification succeeds.
    assert login(client, "adminuser").status_code == 200
    verify = client.post(
        "/api/v1/auth/mfa/verify",
        headers=headers,
        json={"code": pyotp.TOTP(secret).now()},
    )
    assert verify.status_code == 200
    assert verify.json()["enabled"] is True

    from app.models.mfa import MfaCredential
    from sqlalchemy import select

    with db_factory() as session:
        credential = session.scalars(
            select(MfaCredential).where(MfaCredential.user_id == seed_users["administrator"]["id"])
        ).first()
        assert credential.secret_encrypted
        assert secret not in credential.secret_encrypted

    missing = login(client, "adminuser")
    assert missing.status_code == 401
    assert missing.json()["error"] == "mfa_required"
    wrong = login(client, "adminuser", mfa_code="000000")
    assert wrong.status_code == 401
    good = login(client, "adminuser", mfa_code=pyotp.TOTP(secret).now())
    assert good.status_code == 200
    recovery_first = login(client, "adminuser", mfa_code=recovery_codes[0])
    assert recovery_first.status_code == 200
    recovery_reuse = login(client, "adminuser", mfa_code=recovery_codes[0])
    assert recovery_reuse.status_code == 401

    fresh_headers = auth_headers(good.json()["access_token"])
    bad_disable = client.post(
        "/api/v1/auth/mfa/disable",
        headers=fresh_headers,
        json={"current_password": "WrongPass!2026", "code": pyotp.TOTP(secret).now()},
    )
    assert bad_disable.status_code == 403
    disabled = client.post(
        "/api/v1/auth/mfa/disable",
        headers=fresh_headers,
        json={"current_password": PASSWORD, "code": pyotp.TOTP(secret).now()},
    )
    assert disabled.status_code == 200
    assert disabled.json()["enabled"] is False
    assert login(client, "adminuser").status_code == 200


def test_cors_and_error_responses(client, seed_users):
    allowed = client.options(
        "/api/v1/auth/login",
        headers={
            "Origin": "http://localhost:3000",
            "Access-Control-Request-Method": "POST",
        },
    )
    assert allowed.headers.get("access-control-allow-origin") == "http://localhost:3000"
    evil = client.options(
        "/api/v1/auth/login",
        headers={
            "Origin": "http://evil.example",
            "Access-Control-Request-Method": "POST",
        },
    )
    assert evil.headers.get("access-control-allow-origin") is None
    bad_json = client.post(
        "/api/v1/auth/login",
        content="{not json",
        headers={"Content-Type": "application/json"},
    )
    assert bad_json.status_code == 422
    assert "Traceback" not in bad_json.text
    assert "File" not in bad_json.text
    unauth = client.get("/api/v1/auth/me")
    assert unauth.headers["x-content-type-options"] == "nosniff"
    assert unauth.headers["x-frame-options"] == "DENY"
    assert unauth.headers["cache-control"] == "no-store"


def test_security_headers_and_trusted_host(client, seed_users):
    response = client.get("/api/v1/auth/me")
    assert "x-request-id" in response.headers
    bad_host = client.get("/api/v1/auth/me", headers={"Host": "evil.example"})
    assert bad_host.status_code == 400


def test_login_request_size_limit_and_security_headers(client, seed_users):
    huge = client.post(
        "/api/v1/auth/login",
        json={"username": "adminuser", "password": "A" * 20000},
    )
    assert huge.status_code == 413
    assert huge.json() == {"error": "payload_too_large"}


def test_refresh_with_invalid_token_returns_401(client, seed_users):
    bad = client.post("/api/v1/auth/refresh", json={"refresh_token": "x" * 40})
    assert bad.status_code == 401
    assert bad.json() == {"error": "unauthorized"}
