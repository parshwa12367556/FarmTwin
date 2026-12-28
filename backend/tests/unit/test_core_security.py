"""Unit tests: password hashing, tokens, password policy, MFA encryption."""

from __future__ import annotations

import time

import jwt
import pytest

from app.core.config import get_settings
from app.core.exceptions import AppError
from app.core.security import (
    JWT_ALGORITHM,
    create_access_token,
    decode_access_token,
    decrypt_mfa_secret,
    encrypt_mfa_secret,
    generate_refresh_token,
    hash_password,
    hash_token,
    hash_token_legacy,
    verify_token_digest,
    validate_password_strength,
    verify_password,
)


def test_password_hash_is_argon2id_and_salted():
    first = hash_password("StrongPass!2026")
    second = hash_password("StrongPass!2026")
    assert first.startswith("$argon2id$")
    assert first != second
    assert "StrongPass!2026" not in first
    assert verify_password("StrongPass!2026", first) is True
    assert verify_password("WrongPass!2026", first) is False


def test_access_token_roundtrip_and_claims():
    settings = get_settings()
    token, expires_in = create_access_token(
        user_id=7,
        username="adminuser",
        role="administrator",
        session_key="session-key-123",
        settings=settings,
    )
    assert expires_in == settings.access_token_minutes * 60
    claims = decode_access_token(token, settings)
    assert claims["sub"] == "7"
    assert claims["role"] == "administrator"
    assert claims["sid"] == "session-key-123"
    assert claims["type"] == "access"


def test_tampered_token_is_rejected():
    settings = get_settings()
    token, _ = create_access_token(
        user_id=1, username="a", role="viewer", session_key="s", settings=settings
    )
    tampered = token[:-3] + ("aaa" if not token.endswith("aaa") else "bbb")
    with pytest.raises(AppError) as exc:
        decode_access_token(tampered, settings)
    assert exc.value.status_code == 401
    assert exc.value.error == "unauthorized"


def test_expired_token_is_rejected():
    settings = get_settings()
    now = int(time.time())
    expired = jwt.encode(
        {
            "sub": "1",
            "username": "a",
            "role": "viewer",
            "sid": "s",
            "jti": "j",
            "type": "access",
            "iss": "farmtwin",
            "aud": "farmtwin-api",
            "iat": now - 100,
            "exp": now - 10,
        },
        settings.secret_key,
        algorithm=JWT_ALGORITHM,
    )
    with pytest.raises(AppError) as exc:
        decode_access_token(expired, settings)
    assert exc.value.status_code == 401


def test_wrong_secret_token_is_rejected():
    token, _ = create_access_token(
        user_id=1, username="a", role="viewer", session_key="s", settings=get_settings()
    )
    other = get_settings().model_copy(update={"secret_key": "x" * 40})
    with pytest.raises(AppError):
        decode_access_token(token, other)


def test_password_policy():
    settings = get_settings()
    validate_password_strength("StrongPass!2026", "adminuser", settings)
    for bad in ("short1!A", "alllowercaseletters", "NoDigitsOrSymbols", "Password123!"):
        if bad == "Password123!":
            # 3 classes, long enough, does not contain username -> valid
            validate_password_strength(bad, "adminuser", settings)
            continue
        with pytest.raises(AppError) as exc:
            validate_password_strength(bad, "adminuser", settings)
        assert exc.value.status_code == 422
    with pytest.raises(AppError):
        validate_password_strength("Xadminuser!2026", "adminuser", settings)


def test_token_generation_and_hashing():
    raw = generate_refresh_token()
    assert len(raw) >= 48
    assert raw != generate_refresh_token()
    assert hash_token(raw) == hash_token(raw)
    assert len(hash_token(raw)) == 64
    assert raw not in hash_token(raw)


def test_token_digest_supports_legacy_sha256_and_hmac():
    settings = get_settings()
    raw = generate_refresh_token()
    current = hash_token(raw, settings)
    legacy = hash_token_legacy(raw)

    assert verify_token_digest(raw, current, settings) is True
    assert verify_token_digest(raw, legacy, settings) is True
    assert verify_token_digest("wrong-token", current, settings) is False
    assert verify_token_digest("wrong-token", legacy, settings) is False


def test_device_secret_supports_legacy_sha256_and_hmac():
    from app.core.device_security import (
        generate_device_secret,
        hash_device_secret,
        hash_device_secret_legacy,
        verify_device_secret,
    )

    secret = generate_device_secret()
    current = hash_device_secret(secret)
    legacy = hash_device_secret_legacy(secret)
    assert verify_device_secret(secret, current) is True
    assert verify_device_secret(secret, legacy) is True
    assert verify_device_secret("wrong-secret", current) is False


def test_mfa_secret_encryption_roundtrip():
    encrypted = encrypt_mfa_secret("BASE32SECRET")
    assert "BASE32SECRET" not in encrypted
    assert decrypt_mfa_secret(encrypted) == "BASE32SECRET"
    with pytest.raises (AppError):
        decrypt_mfa_secret(encrypted[:-4] + "AAAA")
