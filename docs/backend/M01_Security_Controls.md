# M01 – Security Design and Control Mapping

| Field | Value |
|---|---|
| Document ID | M01-SEC |
| Title | M01 Authentication Security Design and Control Mapping |
| Version | 2.0.0 |
| Status | Verified – 2026-12-23 verification completed |
| Date | 2026-12-23 |
| Owner | Individual Developer (Project Owner) |
| Controls reviewed | SEC-301..363 (FarmTwin additions) and SEC-001..300 baseline (still blocked by BLK-01) |

## 1. Verification evidence used for this mapping

All evidence below was produced on 2026-12-23 in this repository. Raw reports
are in `docs/backend/evidence/` and are not edited by hand.

| Check | Command | Tool version | Result |
|---|---|---|---|
| Full regression suite | `cd backend && python -m pytest` | pytest 9.0.3, Python 3.12.10 | **64 passed** (50 existing + 14 new); see `M01_Test_Results.md` |
| Python security scan | `python -m bandit -r backend/app backend/scripts -f json -o docs/backend/evidence/bandit_m01_report.json` | Bandit 1.9.4 | **0 issues** after fixing 2 low findings (B110, B101); exit 0 |
| Dependency scan | `python -m pip_audit -r requirements.txt --format json --output docs/backend/evidence/pip_audit_report.json` | pip-audit 2.10.1 | Initial: 50 vulnerabilities in 4 packages. After pin upgrades: **No known vulnerabilities found**, exit 0 |
| Secret scan (history) | `gitleaks detect --source . --config docs/backend/evidence/gitleaks.toml --report-format json --report-path docs/backend/evidence/gitleaks_report.json --redact --no-banner` | Gitleaks 8.30.1 | Initial raw history scan: 1 finding, `build_plan_tree.py` (historical docs helper, generic-api-key false positive on a filename list; file is not in the current tree). Final history scan with documented allowlist: **0 findings**, exit 0 |
| Secret scan (current worktree) | `gitleaks detect --source . --no-git --config docs/backend/evidence/gitleaks.toml --report-format json --report-path docs/backend/evidence/gitleaks_worktree_report.json --redact --no-banner` | Gitleaks 8.30.1 | **0 findings** in current files (excluding local tools and generated evidence reports), exit 0 |
| SQLite concurrency | `cd backend && python -m pytest tests/database/test_concurrency.py -q` | Python 3.12.10, SQLite (WAL) | **8 passed** |
| Backup / restore | `cd backend && python -m pytest tests/database/test_backup_restore.py -q` | Python 3.12.10, SQLite backup API | **1 passed** |
| Password reset security | `cd backend && python -m pytest tests/security/test_password_reset_security.py -q` | pytest 9.0.3 | **5 passed** |

Dependency triage:

| Package | Old pin | Fixed pin | Reason |
|---|---|---|---|
| PyJWT | 2.10.1 | 2.15.1 | pip-audit reported 17 advisory IDs including algorithm allow-list and `crit` handling issues; fixed versions exist |
| cryptography | 44.0.0 | 51.0.1 | pip-audit reported 7 advisory IDs (bundled OpenSSL and parsing issues); fixed versions exist |
| Starlette | 0.41.3 | 1.11.2 | pip-audit reported 7 advisory IDs (Host header, Range, multipart, static path issues); FastAPI upgraded with it |
| FastAPI | 0.115.6 | 0.168.4 | Required compatible release for Starlette 1.11.2 |
| pytest | 8.3.5 | 9.0.3 | pip-audit reported 1 advisory; test-only dependency; full suite passes on 9.0.3 |

The advisories were not ignored or suppressed. The affected pins were changed
and the full suite + pip-audit were rerun.

## 2. Implemented controls and evidence

Status values: `VERIFIED PASS`, `IMPLEMENTED — NOT VERIFIED`, `NOT STARTED`,
`NOT APPLICABLE`. Evidence is from the verification run above unless stated.

| Control | Requirement summary | Implementation files | Test / scan evidence | Status |
|---|---|---|---|---|
| SEC-301 | Passwords only as Argon2id/bcrypt; no plain text | `app/core/security.py` | `test_core_security.py::test_password_hash_is_argon2id_and_salted`, `test_security.py::test_sensitive_information_not_exposed`, backup raw-byte check | VERIFIED PASS |
| SEC-302 | Short access token, logout ends session, no token in URL/log | `core/security.py`, `services/auth_service.py`, `services/session_service.py` | `test_auth_api.py::test_logout_revokes_access_and_refresh`, `test_refresh_rotation_and_old_token_rejected`, `test_security.py::test_expired_tampered_and_revoked_tokens`, `test_concurrency.py::test_concurrent_refresh_same_token_only_one_succeeds` | VERIFIED PASS |
| SEC-303 | Role check on every protected route, default deny | `permissions/dependencies.py`, `modules/m01_auth/router.py` | `test_security.py::test_every_protected_route_requires_token`, `test_viewer_blocked_from_write_routes`, `test_privilege_escalation_blocked` | VERIFIED PASS |
| SEC-304 | Block privilege escalation; no self role change | `services/user_service.py`, `services/role_service.py` | `test_users_roles_api.py::test_role_change_requires_admin_password_and_blocks_self`, `test_security.py::test_privilege_escalation_blocked` | VERIFIED PASS |
| SEC-305 | Privileged actions need password re-entry | `services/user_service.py`, `services/role_service.py` | `test_users_roles_api.py::test_role_change_requires_admin_password_and_blocks_self`, `test_role_and_permission_management` | VERIFIED PASS (M01 actions) |
| SEC-306 | Failed-login limit + lockout + log event | `services/auth_service.py`, `core/rate_limit.py` | `test_security.py::test_brute_force_lockout_and_audit`, `test_login_rate_limit`, `test_concurrency.py::test_concurrent_failed_logins_lock_account_consistently` | VERIFIED PASS (atomic counter fixed a concurrent-lockout bypass) |
| SEC-307 | No default password; strong first-admin password | `scripts/create_admin.py`, `services/bootstrap_service.py`, migration | `test_database.py::test_migration_upgrade_downgrade_and_audit_trigger` (0 users seeded), manual CLI smoke test | VERIFIED PASS |
| SEC-314 | Secrets/tokens never in frontend, public files or logs | `.env.example`, `core/config.py`, `core/logging.py`, HMAC-SHA-256 token and device digests | Gitleaks current worktree 0 findings; history scan 1 documented non-secret false positive in removed docs helper; `.env` and DB files ignored; no frontend code; `test_password_reset_security.py::test_reset_tokens_never_appear_in_logs` | VERIFIED PASS (M01) |
| SEC-325 | Parameterized SQLAlchemy queries only | `app/repositories/*.py`, models | Bandit 0 issues; code review; database tests | VERIFIED PASS |
| SEC-326 | Validate every request with schemas; 4xx no state change | `app/schemas/*.py`, `app/main.py` | `test_users_roles_api.py::test_user_creation_validation_errors_are_safe`, `test_security.py::test_cors_and_error_responses` | VERIFIED PASS |
| SEC-331 | Request size and rate limits | Body-size middleware (Content-Length and chunked), `core/rate_limit.py`, `core/cookies.py` uses socket peer IP unless the peer is in `FT_TRUSTED_PROXY_IPS` (prevents `X-Forwarded-For` rate-limit bypass) | `test_security.py::test_login_rate_limit`, `test_login_request_size_limit_and_security_headers`; `test_security_headers_and_proxy.py` | VERIFIED PASS (M01 routes) |
| SEC-067..069 | CSP, clickjacking and browser security headers | `app/main.py` adds CSP (`default-src 'none'; frame-ancestors 'none'` on `/api/`), `X-Frame-Options: DENY`, `X-Content-Type-Options`, `Referrer-Policy`, `Cache-Control`, `Permissions-Policy`, COOP and HSTS for HTTPS/production | `test_security_headers_and_proxy.py::test_security_headers_include_csp_and_hsts` | VERIFIED PASS |
| SEC-332 | CORS restricted to known origin, no wildcard | `app/main.py` | `test_security.py::test_cors_and_error_responses` | VERIFIED PASS |
| SEC-334 | Generic errors; no stack traces, SQL, secrets, internal IDs | `app/main.py`, `core/exceptions.py` | `test_users_roles_api.py::test_user_creation_validation_errors_are_safe`, `test_security.py::test_cors_and_error_responses` | VERIFIED PASS |
| SEC-346 | Collect only needed account data | `models/user.py`, `schemas/user.py` | Scope review: username, optional email, optional full name, role, status, password hash only; no phone/address/date of birth; email is optional and required by the brief for unique-email handling (TD-M01-07) | VERIFIED PASS (scope review; retention period remains an owner decision) |
| SEC-349 | Admin can delete user data | `services/user_service.py` | `test_users_roles_api.py::test_delete_user_anonymises_and_blocks_login` | VERIFIED PASS |
| SEC-351 | Log security events | `services/audit_service.py`, `models/audit.py`, `migrations/...` | `test_security.py::test_brute_force_lockout_and_audit`, `test_mfa_full_workflow`; trigger test in `test_database.py`; `test_concurrency.py::test_simultaneous_audit_writes` (20 concurrent writes, all recorded) | VERIFIED PASS |
| SEC-352 | Logs contain no passwords/tokens/secrets | `core/logging.py`, `services/audit_service.py` | `test_password_reset_security.py::test_reset_tokens_never_appear_in_logs`; `test_security.py::test_sensitive_information_not_exposed`; code review of logging/audit call sites; Bandit/Gitleaks clean | VERIFIED PASS (M01) |
| SEC-354 | UTC events; security logs stored in DB and append-only | `database/base.py`, `models/audit.py`, migration triggers | `test_database.py::test_migration_upgrade_downgrade_and_audit_trigger` (UPDATE/DELETE aborted); backup test compares audit rows after restore | VERIFIED PASS (UTC/append-only) |
| SEC-356 | Pin dependencies; run Bandit and pip-audit | `requirements.txt` (all pins present) | Bandit 1.9.4: 0 issues; pip-audit 2.10.1: 0 known vulnerabilities after upgrades; reports in `docs/backend/evidence/` | VERIFIED PASS |
| SEC-357 | Security regression tests before phase exit | `backend/tests/` | Full suite after final code change: **64 passed**; no tests skipped or weakened | VERIFIED PASS |
| SEC-358 | Backup before migration; test restore | `M01_Backup_Restore_Procedure.md`, `tests/database/test_backup_restore.py` | Temporary SQLite backup + separate restore passed: integrity/FK checks, table row consistency, migration compatibility, login on restored DB, no plaintext passwords in backup | VERIFIED PASS (procedure/test; scheduled production backup job not yet configured) |
| SEC-361 | Foreign keys on; transactions; rollback | `database/session.py`, `database/base.py` | `test_database.py::test_foreign_keys_enabled_and_cascade`, `test_foreign_key_violation_rolls_back`, `test_transaction_rollback_leaves_no_partial_user`, migration test, backup FK check, `test_concurrency.py::test_sqlite_pragmas` | VERIFIED PASS |
| SEC-362 | WAL + busy timeout; concurrent read/write test | `database/session.py` | `test_concurrency.py`: WAL, busy_timeout=5000, 4 concurrent logins, 5 concurrent failed logins with lockout, 4 concurrent refreshes (one winner), concurrent logout/session list, 20 concurrent audit writes, lock wait/release test | VERIFIED PASS (atomic counter and refresh rotation fixes applied) |
| SEC-363 | Telemetry retention/archival policy | Out of M01 scope | — | NOT APPLICABLE (M01; user deletion covered by SEC-349) |

## 3. Concurrency findings fixed during verification

| Finding | Effect before fix | Fix | Evidence |
|---|---|---|---|
| Refresh rotation was read-then-write | Two concurrent refreshes with the same token could both succeed and issue two new tokens | Conditional `UPDATE` in `session_repo.rotate_refresh_token` with `WHERE id=? AND refresh_token_hash=? AND revoked_at IS NULL`; loser gets 401 | `test_concurrent_refresh_same_token_only_one_succeeds` |
| Failed-login counter was read-modify-write | Concurrent failed logins lost increments; 5 parallel failures all returned 401 and lockout did not trigger | Single SQL `UPDATE` with window logic (`_register_failed_attempt`); lock check after the atomic increment | `test_concurrent_failed_logins_lock_account_consistently` |
| Reset token stayed valid after password change | A token issued before a password change could still reset the password | `password_service.change_password` calls `reset_repo.invalidate_unused_for_user` | `test_password_change_invalidates_pending_reset_token` |

No critical or high-severity issue was found in these tests. Both race
conditions were medium-severity logic issues and are fixed and retested.

## 4. Additional M01 security requirements from the module brief

| Area | Handling | Status |
|---|---|---|
| Brute-force protection | Account lockout (`FT_MAX_FAILED_LOGINS`, window, lockout minutes), per-IP login rate limit, failed MFA counts toward lockout; failed attempts now increment atomically under concurrency | VERIFIED PASS |
| Account enumeration | Same 401 body for unknown user/wrong password/inactive account; dummy Argon2 verify for unknown/inactive users; forgot-password response identical for known and unknown users. Forgot-password timing still differs (token write only for known user); low risk noted. | VERIFIED PASS (response), timing residual noted |
| Session security | Hashed refresh tokens, atomic rotation, revocation, active-session list, max concurrent sessions, session check on every request | VERIFIED PASS |
| Token expiry and revocation | JWT `exp` checked; revoked/expired sessions rejected; logout revokes; password change/reset revokes all | VERIFIED PASS |
| Default-deny authorization | Route dependency requires permission; role loaded from DB | VERIFIED PASS |
| Input validation / SQL injection | Pydantic schemas; SQLAlchemy bound queries; Bandit clean | VERIFIED PASS |
| CSRF | Bearer tokens only, no cookies; CORS allowlist; CSRF not applicable | NOT APPLICABLE |
| Secure cookie settings | No cookies used | NOT APPLICABLE |
| MFA protection | TOTP + recovery codes, encrypted secret, re-auth to disable; optional role enforcement config | VERIFIED PASS |
| Audit logging protection | Append-only DB triggers; no update/delete repository methods; no secrets in metadata; concurrent writes tested | VERIFIED PASS |
| Secret management | `FT_*` env variables, `.env.example` placeholders, `.env` and DB files in `.gitignore`, no hard-coded secrets; Gitleaks current tree clean | VERIFIED PASS (M01) |
| Error-message security | Generic handler, validation handler strips input | VERIFIED PASS |
| Database access protection | DB file outside web root, ignored by git, backend-only SQLAlchemy access; backup procedure requires protected folder | VERIFIED PASS |
| Dependency security | Versions pinned; vulnerable pins upgraded; pip-audit clean; Bandit clean | VERIFIED PASS |
| Password reset | Secure random token, SHA-256 hash at rest, 15-minute expiry, single use, invalid/expired rejection, token hidden by default and absent from logs; delivery requirements documented | VERIFIED PASS (delivery channel pending owner approval) |

## 5. SEC-001..SEC-300 baseline

The baseline checklist file
`docs/15_Security_and_Privacy/01_UNIVERSAL_SECURITY_CHECKLIST.md` was checked
again on 2026-12-23. It is still a placeholder: the original 300-item text has
not been received, and the file says not to write, guess or reconstruct
SEC-001..SEC-300 from memory. Per BE-001 section 13.1 and ACF-08 (BLK-01), a
full mapping cannot be made. All SEC-001..300 rows remain **NOT STARTED /
BLOCKED (BLK-01)**. No claim is made for these controls, and the placeholder
was not edited.

## 6. Security checklist status summary

| Status | Controls |
|---|---|
| VERIFIED PASS | SEC-301, 302, 303, 304, 305 (M01 actions), 306, 307, 314 (M01), 325, 326, 331 (M01), 332, 334, 346, 349, 351, 352 (M01), 354, 356, 357, 358, 361, 362 |
| IMPLEMENTED — NOT VERIFIED | None for SEC-301..363 in M01 scope |
| NOT STARTED / BLOCKED | SEC-001..300 (BLK-01) |
| NOT APPLICABLE (M01) | SEC-363; CSRF/cookie controls (no cookies, bearer tokens only) |

## 7. Remaining risks and blockers

| ID | Risk | Severity | Status / next action |
|---|---|---|---|
| M01-R1 | Reset token delivery is not implemented; `FT_EXPOSE_RESET_TOKEN=true` exposes the token in the response for local demo/test only | Medium (config-dependent) | Open – owner must approve a local email/SMS channel; default is false and production exposure is forbidden |
| M01-R2 | Login lockout and forgot-password timing can reveal account existence in narrow cases | Low | Accepted for now; generic bodies and dummy hash reduce the risk |
| M01-R3 | MFA enforcement config blocks login until enrollment; enabling it before enrollment can lock an admin out | Low (operational) | Documented; keep a break-glass procedure at deployment |
| M01-R4 | In-memory login rate limiter resets on process restart; only one process is supported | Low | Accepted for the single-process design; account lockout is persisted |
| M01-R5 | Bandit, pip-audit and Gitleaks scans | — | Closed on 2026-12-23: scans executed, 0 open findings after fixes |
| M01-R6 | Concurrent SQLite access and backup/restore | — | Closed on 2026-12-23: concurrency and backup/restore tests passed after race fixes |
| M01-R7 | MFA lost-device recovery is not provided | Low | Open – current path is admin user deletion and recreation |
| M01-R8 | Owner approval of TD-M01-01/02/03/09 for DEC-012/DEC-007 pending | Process | Open – formally documented in `M01_Technical_Decisions.md`; no architecture change made |
| M01-R9 | Scheduled production backup, off-device copy and retention period are not set | Low (process) | Open – deployment decision; procedure and restore test are complete |
| M01-R10 | SEC-001..300 baseline checklist text missing (BLK-01) | Process | Open – provider/owner must supply original checklist before baseline mapping |

No unresolved critical or high-severity security issue remains in M01.
