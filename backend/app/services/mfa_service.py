"""TOTP MFA enrollment, verification and disablement (M01.6).

The TOTP secret is encrypted at rest with a key derived from FT_SECRET_KEY.
Recovery codes are stored as SHA-256 hashes and are single use.
"""

from __future__ import annotations

import json
import secrets
import uuid

import pyotp
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.core.exceptions import AppError
from app.core.security import (
    constant_time_equal,
    decrypt_mfa_secret,
    encrypt_mfa_secret,
    hash_token,
    hash_token_legacy,
    verify_password,
)
from app.database.base import utcnow
from app.models.mfa import MfaCredential
from app.models.user import User
from app.repositories import mfa_repo
from app.services import audit_service

RECOVERY_CODE_COUNT = 8


def _normalize_recovery_code(code: str) -> str:
    return code.strip().upper().replace("-", "").replace(" ", "")


def _generate_recovery_codes() -> list[str]:
    return [secrets.token_hex(5).upper() for _ in range(RECOVERY_CODE_COUNT)]


def _load_hashes(credential: MfaCredential) -> list[str]:
    try:
        data = json.loads(credential.recovery_codes_hashed or "[]")
        return [str(item) for item in data]
    except (ValueError, TypeError):
        return []


def _totp_valid(credential: MfaCredential, code: str, settings: Settings) -> bool:
    if not code.isdigit():
        return False
    secret = decrypt_mfa_secret(credential.secret_encrypted, settings)
    totp = pyotp.TOTP(secret)
    return bool(totp.verify(code, valid_window=1))


def verify_code(db: Session, user: User, code: str) -> bool:
    """Verify a TOTP code or consume a single-use recovery code."""
    settings = get_settings()
    credential = mfa_repo.get_by_user_id(db, user.id)
    if credential is None or not credential.is_enabled:
        return False
    cleaned = code.strip()
    if _totp_valid(credential, cleaned, settings):
        return True
    settings = get_settings()
    candidate_hash = hash_token(_normalize_recovery_code(cleaned), settings)
    legacy_candidate_hash = hash_token_legacy(_normalize_recovery_code(cleaned))
    hashes = _load_hashes(credential)
    for index, stored in enumerate(hashes):
        if (
            constant_time_equal(stored, candidate_hash)
            or constant_time_equal(stored, legacy_candidate_hash)
        ):
            del hashes[index]
            credential.recovery_codes_hashed = json.dumps(hashes)
            db.flush()
            return True
    return False


def enroll(db: Session, user: User) -> tuple[str, str, list[str]]:
    settings = get_settings()
    existing = mfa_repo.get_by_user_id(db, user.id)
    if existing is not None and existing.is_enabled:
        raise AppError(409, "mfa_already_enabled")
    secret = pyotp.random_base32()
    recovery_codes = _generate_recovery_codes()
    hashed_codes = json.dumps(
        [hash_token(_normalize_recovery_code(code)) for code in recovery_codes]
    )
    encrypted_secret = encrypt_mfa_secret(secret, settings)
    if existing is not None:
        existing.secret_encrypted = encrypted_secret
        existing.recovery_codes_hashed = hashed_codes
        existing.is_enabled = False
        existing.confirmed_at = None
    else:
        mfa_repo.add_credential(
            db,
            MfaCredential(
                user_id=user.id,
                secret_encrypted=encrypted_secret,
                recovery_codes_hashed=hashed_codes,
                is_enabled=False,
            ),
        )
    audit_service.record_event(
        db,
        "mfa_enrollment_started",
        actor_user_id=user.id,
        target_user_id=user.id,
    )
    db.commit()
    uri = pyotp.TOTP(secret).provisioning_uri(
        name=user.username, issuer_name=settings.mfa_issuer
    )
    return secret, uri, recovery_codes


def verify_enrollment(db: Session, user: User, code: str) -> None:
    settings = get_settings()
    credential = mfa_repo.get_by_user_id(db, user.id)
    if credential is None:
        raise AppError(400, "mfa_not_enrolled")
    if credential.is_enabled:
        raise AppError(409, "mfa_already_enabled")
    if not _totp_valid(credential, code.strip(), settings):
        raise AppError(401, "invalid_mfa_code")
    credential.is_enabled = True
    credential.confirmed_at = utcnow()
    audit_service.record_event(
        db,
        "mfa_enabled",
        actor_user_id=user.id,
        target_user_id=user.id,
    )
    db.commit()


def disable(db: Session, user: User, current_password: str, code: str) -> None:
    credential = mfa_repo.get_by_user_id(db, user.id)
    if credential is None or not credential.is_enabled:
        raise AppError(400, "mfa_not_enrolled")
    if not verify_password(current_password, user.password_hash):
        audit_service.record_event(
            db,
            "mfa_disable_failed",
            actor_user_id=user.id,
            target_user_id=user.id,
            metadata={"reason": "reauthentication_failed"},
        )
        db.commit()
        raise AppError(403, "reauthentication_failed")
    if not verify_code(db, user, code):
        raise AppError(401, "invalid_mfa_code")
    mfa_repo.delete_credential(db, credential)
    audit_service.record_event(
        db,
        "mfa_disabled",
        actor_user_id=user.id,
        target_user_id=user.id,
    )
    db.commit()
