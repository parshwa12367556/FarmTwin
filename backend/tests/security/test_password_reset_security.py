"""Security verification tests for the password-reset workflow (M01.5)."""

from __future__ import annotations

import json
import logging
from datetime import timedelta

from sqlalchemy import select, func

from app.core.config import Settings, get_settings
from app.core.security import hash_token, hash_token_legacy
from app.database.base import utcnow
from app.models.audit import AuthAuditEvent
from app.models.password_reset import PasswordResetToken
from tests.conftest import PASSWORD, auth_headers, login


def test_reset_token_stored_hashed_with_expiry_and_single_use(
    client, seed_users, db_factory
):
    response = client.post(
        "/api/v1/auth/password/forgot", json={"username": "vieweruser"}
    )
    assert response.status_code == 200
    token = response.json()["reset_token"]
    assert token and len(token) >= 40

    with db_factory() as session:
        row = session.scalars(
            select(PasswordResetToken).where(
                PasswordResetToken.token_hash == hash_token(token)
            )
        ).first()
        assert row is not None
        assert row.token_hash != token
        assert len(row.token_hash) == 64
        assert row.used_at is None
        expires = row.expires_at
        if expires.tzinfo is None:
            from datetime import timezone

            expires = expires.replace(tzinfo=timezone.utc)
        assert expires > utcnow()
        assert expires <= utcnow() + timedelta(minutes=16)
        all_rows = session.scalars(select(PasswordResetToken)).all()
        assert all(token not in (item.token_hash or "") for item in all_rows)

    reset = client.post(
        "/api/v1/auth/password/reset",
        json={"token": token, "new_password": "ResetSecure!2028"},
    )
    assert reset.status_code == 200
    with db_factory() as session:
        row = session.scalars(
            select(PasswordResetToken).where(
                PasswordResetToken.token_hash == hash_token(token)
            )
        ).first()
        assert row.used_at is not None
    reused = client.post(
        "/api/v1/auth/password/reset",
        json={"token": token, "new_password": "ResetSecure!2029"},
    )
    assert reused.status_code == 401
    assert reused.json() == {"error": "invalid_reset_token"}


def test_legacy_reset_digest_is_accepted_and_migrated(
    client, seed_users, db_factory
):
    token = client.post(
        "/api/v1/auth/password/forgot", json={"username": "vieweruser"}
    ).json()["reset_token"]
    with db_factory() as session:
        row = session.scalars(
            select(PasswordResetToken).where(
                PasswordResetToken.token_hash == hash_token(token)
            )
        ).first()
        assert row is not None
        row.token_hash = hash_token_legacy(token)
        session.commit()

    reset = client.post(
        "/api/v1/auth/password/reset",
        json={"token": token, "new_password": "LegacyReset!2028"},
    )
    assert reset.status_code == 200
    with db_factory() as session:
        row = session.scalars(
            select(PasswordResetToken).where(
                PasswordResetToken.token_hash == hash_token(token)
            )
        ).first()
        assert row is not None
        assert row.used_at is not None


def test_expired_and_invalid_reset_tokens_rejected(client, seed_users, db_factory):
    token = client.post(
        "/api/v1/auth/password/forgot", json={"username": "operatoruser"}
    ).json()["reset_token"]
    with db_factory() as session:
        row = session.scalars(
            select(PasswordResetToken).where(
                PasswordResetToken.token_hash == hash_token(token)
            )
        ).first()
        row.expires_at = utcnow() - timedelta(seconds=1)
        session.commit()
    expired = client.post(
        "/api/v1/auth/password/reset",
        json={"token": token, "new_password": "ResetSecure!2028"},
    )
    assert expired.status_code == 401
    assert expired.json() == {"error": "invalid_reset_token"}
    for bad_token in ("x" * 40, "", "not-a-real-token-1234567890"):
        response = client.post(
            "/api/v1/auth/password/reset",
            json={"token": bad_token, "new_password": "ResetSecure!2028"},
        )
        assert response.status_code in (401, 422)


def test_production_response_hides_reset_token(client, seed_users, monkeypatch):
    settings = get_settings()
    monkeypatch.setattr(
        "app.services.password_service.get_settings",
        lambda: settings.model_copy(update={"expose_reset_token": False}),
    )
    response = client.post(
        "/api/v1/auth/password/forgot", json={"username": "vieweruser"}
    )
    assert response.status_code == 200
    body = response.json()
    assert body["reset_token"] is None
    assert set(body.keys()) == {"message", "reset_token"}
    assert Settings.model_fields["expose_reset_token"].default is False


def test_reset_tokens_never_appear_in_logs(client, seed_users, caplog):
    caplog.set_level(logging.INFO)
    response = client.post(
        "/api/v1/auth/password/forgot", json={"username": "vieweruser"}
    )
    token = response.json()["reset_token"]
    client.post(
        "/api/v1/auth/password/reset",
        json={"token": token, "new_password": "ResetSecure!2028"},
    )
    assert token not in caplog.text
    assert "ResetSecure!2028" not in caplog.text


def test_password_change_invalidates_pending_reset_token(client, seed_users, db_factory):
    token = client.post(
        "/api/v1/auth/password/forgot", json={"username": "vieweruser"}
    ).json()["reset_token"]
    tokens = login(client, "vieweruser").json()
    changed = client.post(
        "/api/v1/auth/password/change",
        headers=auth_headers(tokens["access_token"]),
        json={"current_password": PASSWORD, "new_password": "NewStrongPass!2027"},
    )
    assert changed.status_code == 200
    reset = client.post(
        "/api/v1/auth/password/reset",
        json={"token": token, "new_password": "ResetSecure!2028"},
    )
    assert reset.status_code == 401
    with db_factory() as session:
        count = session.scalars(
            select(func.count(AuthAuditEvent.id)).where(
                AuthAuditEvent.event_type == "password_reset_requested"
            )
        ).one()
        assert count == 1
