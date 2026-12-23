# M01 – Test Cases and Results

| Field | Value |
|---|---|
| Document ID | M01-TEST |
| Title | M01 Test Cases and Results |
| Version | 2.0.0 |
| Status | Executed – 64 passed |
| Date | 2026-12-23 |
| Command | `cd backend && python -m pytest` |
| Result | **64 passed, 1 warning in 32.39s** (exit 0) |
| Environment | Python 3.12.10, Windows, isolated temporary SQLite file per test |

## 1. Test inventory

| File | Tests | Focus |
|---|---|---|
| `tests/unit/test_core_security.py` | 8 | Argon2id hash/verify, JWT round trip, tampered/expired/wrong-secret tokens, password policy, token generation, MFA encryption |
| `tests/unit/test_permissions_and_sessions.py` | 5 | Approved roles, permission evaluation, role assignment, session expiry, revoked session filtering |
| `tests/api/test_auth_api.py` | 11 | Login, invalid login generic error, `/me`, logout, refresh rotation, sessions, password change, reset flow, reset token reuse, session limit |
| `tests/api/test_users_roles_api.py` | 6 | Admin user create/duplicates/list/update, re-auth and self-role block, suspend/reactivate/disable, delete anonymisation, safe validation errors, role/permission management |
| `tests/security/test_security.py` | 13 | Brute-force lockout + audit, login rate limit, privilege escalation, token required on every protected route, viewer blocks, expired/tampered/revoked tokens, IDOR/cross-user sessions, sensitive info exposure, MFA full workflow, CORS/error headers, trusted host, size limit, invalid refresh |
| `tests/database/test_database.py` | 7 | Alembic upgrade/downgrade + seeds + audit trigger, FK pragma, FK violation rollback, case-insensitive unique username/email, role delete restrict, transaction rollback, append-only repository |
| `tests/database/test_concurrency.py` | 8 | SQLite pragmas, 4 concurrent logins, 5 concurrent failed logins with lockout, 4 concurrent refreshes with one winner, concurrent logout/revocation, concurrent session list + login, 20 concurrent audit writes, busy_timeout lock wait/release |
| `tests/database/test_backup_restore.py` | 1 | Temporary SQLite online backup, integrity/FK checks, separate restore, full row consistency for users/roles/permissions/audit/sessions, migration compatibility, login on restored DB, no plaintext passwords in backup |
| `tests/security/test_password_reset_security.py` | 5 | Hashed token storage, expiry, single use, invalid/expired tokens, production response hides token, token absent from logs, password change invalidates pending token |

Total: **64 tests** (50 previous + 14 added during final verification).

## 2. Requirement-to-test traceability

| Requirement | Test evidence |
|---|---|
| FR-M01-01 login + salted hash | `test_password_hash_is_argon2id_and_salted`, `test_login_success_and_me`, `test_invalid_login_generic_error` |
| FR-M01-02 three roles on protected routes | `test_three_approved_roles_only`, `test_every_protected_route_requires_token`, `test_viewer_blocked_from_write_routes` |
| FR-M01-03 token lifetime + logout | `test_logout_revokes_access_and_refresh`, `test_expired_tampered_and_revoked_tokens`, `test_concurrent_refresh_same_token_only_one_succeeds` |
| FR-M01-04 admin create/disable/role change | `test_admin_creates_and_manages_user`, `test_role_change_requires_admin_password_and_blocks_self`, `test_status_suspend_reactivate_disable_revokes_tokens` |
| FR-M01-05 lockout + audit | `test_brute_force_lockout_and_audit`, `test_concurrent_failed_logins_lock_account_consistently` |
| M01.5 password reset / reuse | `test_password_reset_flow_single_use`, `test_password_reset_rejects_bad_token_and_password_reuse`, all 5 tests in `test_password_reset_security.py` |
| M01.6 MFA | `test_mfa_full_workflow` |
| M01.7 sessions | `test_session_list_and_revoke_own_session`, `test_refresh_rotation_and_old_token_rejected`, `test_session_limit_enforced` |
| M01.8 audit | `test_brute_force_lockout_and_audit`, `test_sensitive_information_not_exposed`, `test_migration_upgrade_downgrade_and_audit_trigger`, `test_simultaneous_audit_writes` |
| ST-AUTH-01..07 | Covered across unit/API/security tests (see rows above) |
| DB migration up/down | `test_migration_upgrade_downgrade_and_audit_trigger`; backup test runs `upgrade head` on restored DB |
| SEC-358 backup/restore | `test_backup_restore_consistency_and_migration_compatibility` |
| SEC-362 concurrency | All 8 tests in `tests/database/test_concurrency.py` |
| SEC-349 deletion | `test_delete_user_anonymises_and_blocks_login` |

## 3. Actual run output

```
$ cd backend && python -m pytest -ra
... (64 dots) ...
64 passed, 1 warning in 32.39s
EXIT:0
```

The one warning is a Starlette deprecation notice from TestClient about
`httpx`/`httpx2`. It does not affect test results.

Focused verification runs on 2026-12-23:

| Command | Result |
|---|---|
| `python -m pytest tests/database/test_concurrency.py -q` | 8 passed |
| `python -m pytest tests/database/test_backup_restore.py -q` | 1 passed |
| `python -m pytest tests/security/test_password_reset_security.py -q` | 5 passed |
| Bandit (`python -m bandit -r backend/app backend/scripts`) | 0 issues, exit 0 |
| pip-audit (`python -m pip_audit -r requirements.txt`) | No known vulnerabilities found, exit 0 |
| Gitleaks worktree and history (after documented allowlist) | 0 findings, exit 0 |

Alembic migration check on a temporary DB: upgrade created 3 roles, 19
permissions, 30 role-permission mappings, 2 audit triggers, 0 users;
downgrade removed the M01 tables; upgrade succeeded again.

Setup script smoke test on a temporary migrated DB: `create_admin.py` created
one active administrator and assigned the administrator role. A password that
contained the username was correctly rejected by the password policy.

## 4. Scan findings found and fixed during verification

1. **pip-audit (initial)**: 50 known vulnerabilities in 4 packages (PyJWT
   2.10.1, cryptography 44.0.0, Starlette 0.41.3, pytest 8.3.5). Pins were
   upgraded in `requirements.txt` (FastAPI 0.168.4, Starlette 1.11.2, PyJWT
   2.15.1, cryptography 51.0.1, pytest 9.0.3) and the full suite + pip-audit
   were rerun. Final scan: 0 known vulnerabilities.
2. **Bandit (initial)**: 2 low findings. B110 `try/except/pass` in
   `database/session.py` and B101 `assert` in `services/auth_service.py`.
   Both were fixed; final Bandit scan: 0 issues.
3. **Gitleaks (history initial)**: 1 `generic-api-key` finding in old
   `build_plan_tree.py` (a documentation tree generator not in the current
   worktree). The matched text was a list of markdown filenames, not a
   credential. The raw report is kept as
   `evidence/gitleaks_history_initial_report.json`; the final history scan
   uses a documented allowlist for that path and returns 0 findings.
4. **Concurrency tests found two logic races**:
   - concurrent refresh with one token could succeed twice -> fixed with an
     atomic conditional update;
   - concurrent failed logins lost lockout increments -> fixed with an atomic
     SQL increment and lock check.
   Both fixes are retested and covered by concurrency tests.

## 5. Not tested / not run

- OWASP ZAP or other dynamic web scan (not part of this task; no running
  deployed service was scanned).
- npm audit / frontend tests (no frontend code changed; M01 only).
- Real email/SMS reset-token delivery (no provider in approved scope; delivery
  requirements documented in `M01_Password_Reset_Delivery_Requirements.md`).
- A full 300-control SEC-001..300 mapping (baseline checklist text missing,
  BLK-01; universal checklist remains a placeholder).
- Production scheduled backup job, retention and off-device copy (procedure
  and restore test are complete; schedule is a deployment decision).
- Multi-process load test (approved deployment is one backend process; the
  in-memory login rate limiter is per process, while lockout is in SQLite).
