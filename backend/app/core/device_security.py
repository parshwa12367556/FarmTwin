"""Device identifiers and credential helpers for M02 (SEC-308, SEC-314, SEC-317).

Device secrets are high-entropy random values (256 bits). Only the SHA-256
hash is stored in SQLite; the plaintext is returned once on registration or
credential rotation and is never logged.
"""

from __future__ import annotations

import hashlib
import hmac
import secrets
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.hkdf import HKDF

from app.core.config import Settings, get_settings

ROBOT_UID_PREFIX = "rb-"
DEVICE_ID_PREFIX = "dev-"
_DEVICE_SECRET_BYTES = 32


def generate_robot_uid() -> str:
    return f"{ROBOT_UID_PREFIX}{secrets.token_hex(8)}"


def generate_device_id() -> str:
    return f"{DEVICE_ID_PREFIX}{secrets.token_hex(8)}"


def generate_device_secret() -> str:
    return secrets.token_urlsafe(_DEVICE_SECRET_BYTES)


def _device_secret_key(settings: Settings | None = None) -> bytes:
    cfg = settings or get_settings()
    return HKDF(
        algorithm=hashes.SHA256(),
        length=32,
        salt=b"farmtwin-device-secret-digest",
        info=b"device-secret-hmac-sha256-v1",
    ).derive(cfg.secret_key.encode("utf-8"))


def hash_device_secret(secret: str, settings: Settings | None = None) -> str:
    """HMAC-SHA-256 for a high-entropy device secret."""
    return hmac.new(
        _device_secret_key(settings),
        secret.encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()


def hash_device_secret_legacy(secret: str) -> str:
    # Legacy compatibility for credentials created before keyed device digests.
    # lgtm[py/weak-sensitive-data-hashing] - device secrets are
    # high-entropy random values, and SHA-256 is only used for legacy lookup.
    return hashlib.sha256(secret.encode("utf-8")).hexdigest()


def verify_device_secret(
    secret: str,
    secret_hash: str,
    settings: Settings | None = None,
) -> bool:
    candidate = hash_device_secret(secret, settings)
    if hmac.compare_digest(candidate.encode("utf-8"), secret_hash.encode("utf-8")):
        return True
    legacy = hash_device_secret_legacy(secret)
    return hmac.compare_digest(legacy.encode("utf-8"), secret_hash.encode("utf-8"))
