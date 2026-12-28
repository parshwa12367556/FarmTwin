"""Password hashing, JWT tokens, reset tokens and MFA secret protection.

Argon2id is used through argon2-cffi (DEC-012 technical decision TD-M01-01).
No custom hashing is implemented. Secret values are never logged.
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import secrets
import uuid
from datetime import timedelta, timezone

import jwt
from argon2 import PasswordHasher, Type
from argon2.exceptions import InvalidHashError, VerificationError, VerifyMismatchError
from cryptography.fernet import Fernet, InvalidToken
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.hkdf import HKDF

from app.core.config import Settings, get_settings
from app.core.exceptions import AppError
from app.database.base import utcnow

JWT_ALGORITHM = "HS256"
JWT_ISSUER = "farmtwin"
JWT_AUDIENCE = "farmtwin-api"

# OWASP-recommended Argon2id parameters (recorded in M01 security docs).
_hasher = PasswordHasher(
    time_cost=3,
    memory_cost=65536,
    parallelism=4,
    hash_len=32,
    salt_len=16,
    type=Type.ID,
)

_DUMMY_HASH = _hasher.hash("farmtwin-dummy-password-for-timing-only")


def hash_password(password: str) -> str:
    return _hasher.hash(password)


def verify_password(password: str, password_hash: str) -> bool:
    try:
        return _hasher.verify(password_hash, password)
    except (VerifyMismatchError, VerificationError, InvalidHashError):
        return False


def verify_dummy_password(password: str) -> None:
    """Run a real hash check for unknown users to reduce timing leakage."""
    try:
        _hasher.verify(_DUMMY_HASH, password)
    except (VerifyMismatchError, VerificationError, InvalidHashError):
        pass


def validate_password_strength(password: str, username: str, settings: Settings) -> None:
    """Validate password length, composition and relation to username."""
    messages: list[str] = []
    if len(password) < settings.password_min_length:
        messages.append(
            f"Password must be at least {settings.password_min_length} characters"
        )
    if len(password) > settings.password_max_length:
        messages.append(
            f"Password must be at most {settings.password_max_length} characters"
        )
    if password.strip() != password or " " in password:
        messages.append("Password must not contain spaces")
    classes = sum(
        [
            any(c.islower() for c in password),
            any(c.isupper() for c in password),
            any(c.isdigit() for c in password),
            any(not c.isalnum() for c in password if not c.isspace()),
        ]
    )
    if classes < 3:
        messages.append(
            "Password must contain at least three of: lowercase, uppercase, digit, symbol"
        )
    if username and len(username) >= 3 and username.lower() in password.lower():
        messages.append("Password must not contain the username")
    if messages:
        raise AppError(
            422,
            "validation_error",
            errors=[{"field": "password", "message": m} for m in messages],
        )


def _access_token_minutes(settings: Settings) -> int:
    return settings.access_token_minutes


def create_access_token(
    *,
    user_id: int,
    username: str,
    role: str,
    session_key: str,
    settings: Settings | None = None,
) -> tuple[str, int]:
    cfg = settings or get_settings()
    now = utcnow()
    expires_delta = timedelta(minutes=_access_token_minutes(cfg))
    claims = {
        "sub": str(user_id),
        "username": username,
        "role": role,
        "sid": session_key,
        "jti": str(uuid.uuid4()),
        "type": "access",
        "iss": JWT_ISSUER,
        "aud": JWT_AUDIENCE,
        "iat": int(now.timestamp()),
        "exp": int((now + expires_delta).timestamp()),
    }
    token = jwt.encode(claims, cfg.secret_key, algorithm=JWT_ALGORITHM)
    return token, int(expires_delta.total_seconds())


def decode_access_token(token: str, settings: Settings | None = None) -> dict:
    cfg = settings or get_settings()
    try:
        claims = jwt.decode(
            token,
            cfg.secret_key,
            algorithms=[JWT_ALGORITHM],
            audience=JWT_AUDIENCE,
            issuer=JWT_ISSUER,
            options={"require": ["exp", "iat", "sub", "jti", "sid", "type"]},
        )
    except jwt.ExpiredSignatureError as exc:
        raise AppError(401, "unauthorized") from exc
    except jwt.InvalidTokenError as exc:
        raise AppError(401, "unauthorized") from exc
    if claims.get("type") != "access" or not str(claims.get("sid", "")):
        raise AppError(401, "unauthorized")
    return claims


def generate_refresh_token() -> str:
    return secrets.token_urlsafe(48)


def generate_password_reset_token() -> str:
    return secrets.token_urlsafe(40)


def _token_digest_key(settings: Settings | None = None) -> bytes:
    cfg = settings or get_settings()
    return HKDF(
        algorithm=hashes.SHA256(),
        length=32,
        salt=b"farmtwin-high-entropy-token-digest",
        info=b"token-digest-hmac-sha256-v1",
    ).derive(cfg.secret_key.encode("utf-8"))


def hash_token(token: str, settings: Settings | None = None) -> str:
    """Hash a high-entropy random token with HMAC-SHA-256.

    This is intentionally not password hashing: these values are generated
    with secrets.token_urlsafe and require fast lookup, while HMAC protects
    digest values if the database is copied or disclosed.
    """
    digest = hmac.new(
        _token_digest_key(settings),
        token.encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()
    return digest


def hash_token_legacy(token: str) -> str:
    # Legacy compatibility only. Existing records use SHA-256 digests of
    # 256-bit/stronger random tokens; new records use keyed HMAC-SHA-256.
    # lgtm[py/weak-sensitive-data-hashing] - SHA-256 is appropriate here
    # only for high-entropy legacy token digests, never passwords.
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def constant_time_equal(left: str, right: str) -> bool:
    return hmac.compare_digest(left.encode("utf-8"), right.encode("utf-8"))


def verify_token_digest(
    token: str,
    stored_digest: str,
    settings: Settings | None = None,
) -> bool:
    candidate = hash_token(token, settings)
    if constant_time_equal(candidate, stored_digest):
        return True
    legacy_candidate = hash_token_legacy(token)
    return constant_time_equal(legacy_candidate, stored_digest)


def _fernet(secret_key: str) -> Fernet:
    derived = HKDF(
        algorithm=hashes.SHA256(),
        length=32,
        salt=b"farmtwin-m01-mfa",
        info=b"mfa-secret-encryption-v1",
    ).derive(secret_key.encode("utf-8"))
    return Fernet(base64.urlsafe_b64encode(derived))


def encrypt_mfa_secret(secret: str, settings: Settings | None = None) -> str:
    cfg = settings or get_settings()
    return _fernet(cfg.secret_key).encrypt(secret.encode("utf-8")).decode("utf-8")


def decrypt_mfa_secret(token: str, settings: Settings | None = None) -> str:
    cfg = settings or get_settings()
    try:
        return _fernet(cfg.secret_key).decrypt(token.encode("utf-8")).decode("utf-8")
    except InvalidToken as exc:
        raise AppError(401, "unauthorized") from exc


def utc_timestamp(value) -> int:
    """Convert a stored (possibly naive) UTC datetime to a Unix timestamp."""
    from app.database.base import ensure_utc

    normalized = ensure_utc(value)
    return int(normalized.astimezone(timezone.utc).timestamp())
