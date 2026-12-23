"""Device identifiers and credential helpers for M02 (SEC-308, SEC-314, SEC-317).

Device secrets are high-entropy random values (256 bits). Only the SHA-256
hash is stored in SQLite; the plaintext is returned once on registration or
credential rotation and is never logged.
"""

from __future__ import annotations

import hashlib
import hmac
import secrets

ROBOT_UID_PREFIX = "rb-"
DEVICE_ID_PREFIX = "dev-"
_DEVICE_SECRET_BYTES = 32


def generate_robot_uid() -> str:
    return f"{ROBOT_UID_PREFIX}{secrets.token_hex(8)}"


def generate_device_id() -> str:
    return f"{DEVICE_ID_PREFIX}{secrets.token_hex(8)}"


def generate_device_secret() -> str:
    return secrets.token_urlsafe(_DEVICE_SECRET_BYTES)


def hash_device_secret(secret: str) -> str:
    return hashlib.sha256(secret.encode("utf-8")).hexdigest()


def verify_device_secret(secret: str, secret_hash: str) -> bool:
    candidate = hash_device_secret(secret)
    return hmac.compare_digest(candidate.encode("utf-8"), secret_hash.encode("utf-8"))
