# M01 – Implementation Record and Final Verification Report

| Field | Value |
|---|---|
| Document ID | M01-IMPL |
| Title | M01 Authentication and User Management Implementation and Verification Record |
| Version | 2.0.0 |
| Status | **VERIFIED PASS** – M01 scope (see section 14 for scope limits) |
| Date | 2026-12-23 |
| Owner | Individual Developer (Project Owner) |
| Module | M01 Authentication and User Management |

## 1. Scope and inspection

This task completed the final security verification of M01. M01 was not
rebuilt. No M02–M22 code, frontend code, approved architecture document,
existing account or database was changed. Nothing was committed or pushed.

Files inspected before changes:

- `docs/backend/M01_Implementation_Record.md`, `M01_Technical_Decisions.md`,
  `M01_Security_Controls.md`, `M01_Test_Results.md`, `M01_Module_Specification.md`,
  `M01_Authentication_API.md`, `M01_Database_Design.md`, `M01_Permission_Matrix.md`,
  `M01_Error_Codes.md`, `backend/README.md`.
- Backend implementation under `backend/app/` (core, database, models, schemas,
  repositories, permissions, services, modules/m01_auth, main), migration
  `ef0620edcd78`, `scripts/create_admin.py`, `requirements.txt`, `.env.example`,
  `.gitignore`, and all 50 existing tests.
- `docs/15_Security_and_Privacy/01_UNIVERSAL_SECURITY_CHECKLIST.md` (still a
  placeholder: original SEC-001..300 text missing, BLK-01) and
  `10_SECRETS_AND_DEPENDENCY_MANAGEMENT.md`.
- Git status and history (existing working-tree changes preserved).

Pending items identified before work: Bandit, pip-audit and Gitleaks scans;
SQLite concurrency testing; backup/restore testing; password-reset security
verification; DEC-007/DEC-012 review; security documentation and evidence.

## 2. Files modified and created during verification

Application fixes (no architecture change):

- `backend/app/repositories/session_repo.py` – added atomic
  `rotate_refresh_token` conditional update to stop double refresh success.
- `backend/app/services/auth_service.py` – atomic failed-login counter
  (`_register_failed_attempt`) to stop lost lockout increments under
  concurrency; replaced runtime `assert` with an explicit 401; refresh uses
  the atomic rotation.
- `backend/app/services/password_service.py` – password change invalidates
  pending reset tokens.
- `backend/app/database/session.py` – WAL fallback logs a warning instead of a
  silent `except/pass` (Bandit B110).

Dependencies:

- `requirements.txt` – updated vulnerable pins: FastAPI 0.168.4, Starlette
  1.11.2, PyJWT 2.15.1, cryptography 51.0.1, pytest 9.0.3.

New tests (14):

- `backend/tests/database/test_concurrency.py` (8 tests)
- `backend/tests/database/test_backup_restore.py` (1 test)
- `backend/tests/security/test_password_reset_security.py` (5 tests)

Documentation and evidence:

- Updated `docs/backend/M01_Technical_Decisions.md` (v1.1.0),
  `M01_Security_Controls.md` (v2.0.0), `M01_Test_Results.md` (v2.0.0), and
  this record (v2.0.0).
- New `docs/backend/M01_Backup_Restore_Procedure.md`,
  `docs/backend/M01_Password_Reset_Delivery_Requirements.md`.
- New raw evidence in `docs/backend/evidence/`: `bandit_m01_report.json`,
  `pip_audit_report.json`, `gitleaks_report.json`,
  `gitleaks_worktree_report.json`, `gitleaks_history_initial_report.json`,
  `gitleaks.toml`.

Not changed: frontend, M02+ code, migration schema, seeded roles/permissions,
existing users/passwords, project database, approved docs, FT-PM-03.
Existing unrelated working-tree changes (`models/role.py`, `migrations/env.py`,
migration file, earlier docs/tests) were preserved.

## 3. Security scans and results

| Tool | Version | Command (from repo root) | Initial result | Final result |
|---|---|---|---|---|
| Bandit | 1.9.4 | `python -m bandit -r backend/app backend/scripts -f json -o docs/backend/evidence/bandit_m01_report.json` | 2 low (B110, B101), 0 medium/high | **0 issues**, exit 0 |
| pip-audit | 2.10.1 | `python -m pip_audit -r requirements.txt --format json --output docs/backend/evidence/pip_audit_report.json` | 50 known vulnerabilities in 4 packages: PyJWT 17 IDs, cryptography 7, Starlette 7, pytest 1 | **No known vulnerabilities found**, exit 0 (0 vulns across 38 resolved packages) |
| Gitleaks (current worktree) | 8.30.1 | `gitleaks detect --source . --no-git --config docs/backend/evidence/gitleaks.toml --report-format json --report-path docs/backend/evidence/gitleaks_worktree_report.json --redact --no-banner` | 0 findings | **0 findings**, exit 0 |
| Gitleaks (git history) | 8.30.1 | `gitleaks detect --source . --config docs/backend/evidence/gitleaks.toml --report-format json --report-path docs/backend/evidence/gitleaks_report.json --redact --no-banner` | 1 finding: `generic-api-key` in historical `build_plan_tree.py` | **0 findings**, exit 0 with documented non-secret allowlist |

Gitleaks investigation: the initial history finding is in
`build_plan_tree.py`, an old documentation-tree generator that is not in the
current worktree. The matched line is a list of markdown filenames
(`08_Sensor_and_Telemetry_API.md`, etc.), not a credential. No secret exists
to remove or rotate, and history was not rewritten. The raw report is kept as
`evidence/gitleaks_history_initial_report.json`; the final config allowlists
that single historical path and excludes local tools/generated evidence.

Bandit fixes: B110 in `database/session.py` now logs a warning on WAL fallback;
B101 `assert` in `auth_service.py` replaced by an explicit 401 check.

pip-audit fixes: upgraded PyJWT 2.10.1→2.15.1, cryptography 44.0.0→51.0.1,
Starlette 0.41.3→1.11.2, FastAPI 0.115.6→0.168.4 (compatible release) and
pytest 8.3.5→9.0.3. Algorithm and protocol choices did not change. Full suite
and pip-audit were rerun after the upgrades.

Gitleaks binary and temporary install logs were removed after scanning; the
tool is not a project dependency. `docs/backend/evidence/gitleaks.toml` holds
the allowlist used for the final report.

## 4. SQLite concurrency test results

Command: `cd backend && python -m pytest tests/database/test_concurrency.py -q`
→ **8 passed**. SQLite remains the only database; WAL, `busy_timeout=5000`
and foreign keys are set per connection; the engine timeout is 30 seconds.

Covered scenarios:

| Scenario | Result |
|---|---|
| PRAGMAs | `foreign_keys=1`, `busy_timeout=5000`, `journal_mode=wal` |
| 4 concurrent successful logins | All succeed; 4 active sessions; 4 `login_success` audit events; counter stays 0 |
| 5 concurrent failed logins | Lockout triggers (429 responses), counter >= 3, `locked_until` set, `login_locked` audit recorded |
| 4 concurrent refresh requests with the same token | Exactly 1 success; other 3 get 401; old token rejected after; 1 `token_refreshed` event |
| 4 concurrent logouts | All succeed; 0 active sessions; 4 `logout` audit events |
| Concurrent session list + login | All complete; active session count consistent |
| 20 simultaneous audit writes | All 20 rows present (append-only) |
| Write lock held then released | Writer waits (>= 0.25s) and commits after lock release; no lost write |

Two genuine race conditions were found and fixed:

1. **Refresh token double use** – read-then-write rotation allowed concurrent
   callers to both succeed. Fixed with `session_repo.rotate_refresh_token`
   atomic conditional `UPDATE` (`WHERE id=? AND refresh_token_hash=? AND
   revoked_at IS NULL`); the losing caller rolls back and gets 401.
2. **Lockout bypass under concurrency** – failed-login counter was
   read-modify-write, so 5 parallel failures all returned 401 and the counter
   stayed at 1. Fixed with `_register_failed_attempt` single SQL `UPDATE` with
   window reset, followed by lock check. Retested: lockout triggers correctly.

No `database is locked` error occurred in the tests. No duplicate token use or
inconsistent state remains. These tests cover a single-process workload; a
multi-process deployment is outside the approved architecture and not tested.

## 5. Backup and restore results

Command: `cd backend && python -m pytest tests/database/test_backup_restore.py -q`
→ **1 passed**. Full procedure in `M01_Backup_Restore_Procedure.md`.

Verified on temporary SQLite files only (no development database touched):
temporary source DB created with Alembic `upgrade head`; admin + operator
created; login and audit events recorded; backup made with the SQLite online
backup API into `tmp_path/backups`; `PRAGMA integrity_check` = `ok` and empty
`foreign_key_check` on backup; raw backup bytes contain `$argon2id$` and do not
contain test passwords; restored into a separate `tmp_path/restore` copy;
users, roles (3), permissions (19), role assignments, sessions, audit events
and alembic version match the source; `alembic upgrade head` on the restored
file is a clean no-op and `alembic current` shows `ef0620edcd78`; admin login
works on the restored DB; `.gitignore` covers `*.db` and `backups/`.

Open deployment item: no production backup schedule, retention or off-device
copy has been configured yet.

## 6. Password-reset security verification

Command: `cd backend && python -m pytest tests/security/test_password_reset_security.py -q`
→ **5 passed**.

Verified:
- Token uses `secrets.token_urlsafe(32)` (256-bit random); stored only as a
  64-character HMAC-SHA-256 digest; legacy SHA-256 records remain readable
  through compatibility and are migrated on use; plaintext token is not stored.
- Token row has an expiry (default 15 minutes) and `used_at` starts null.
- First reset succeeds and marks `used_at`; second use returns 401
  `invalid_reset_token`.
- Expired token returns 401; invalid/empty tokens are rejected.
- With `FT_EXPOSE_RESET_TOKEN=false`, forgot response has
  `"reset_token": null` and only `message` + `reset_token` keys; the settings
  default is `False`.
- Token and new password do not appear in captured logs.
- A pending reset token is invalidated when the user changes the password.

Delivery: still not implemented. Requirements for a future approved email/SMS
integration are in `M01_Password_Reset_Delivery_Requirements.md`. No provider
was invented or enabled, and production token exposure was not enabled.

## 7. Full regression test results

Command: `cd backend && python -m pytest`
Result: **64 passed, 1 warning in 32.39s**, exit 0.

Breakdown: unit 13, API 17, security 13 + 5, database 7 + 8 + 1 = 64. The
single warning is a Starlette TestClient deprecation notice about
`httpx`/`httpx2`; it does not affect results. No test was skipped or weakened.
All 50 original tests still pass after the fixes and dependency upgrades.
Migration upgrade/downgrade/re-upgrade and restore compatibility pass on
temporary DBs.

## 8. DEC-007 and DEC-012 status

Both items were reviewed in `M01_Technical_Decisions.md` sections 4–5 with
issue, implementation, security implications, architecture consistency,
rationale and recommendation.

- **DEC-012 (password hashing):** recommend approving TD-M01-01 (Argon2id via
  argon2-cffi, unique salt, 64 MiB cost). **Status: formally pending owner
  decision**; FT-PM-03 was not edited and still shows `Pending decision`.
- **DEC-007 (token/role model):** recommend approving TD-M01-02, TD-M01-03 and
  TD-M01-09 (JWT access + opaque rotating hashed refresh session, three
  approved roles, custom roles disabled by default). **Status: formally
  pending owner decision**; no architecture change was made.

The acceptance rule allows these to be formally documented as pending owner
decisions. No implementation defect is open on either item.

## 9. Security checklist updates

`M01_Security_Controls.md` was updated with actual command, version and
result evidence for every control. Final M01 scope statuses:

- **VERIFIED PASS (M01 scope):** SEC-301, 302, 303, 304, 305 (M01 actions),
  306, 307, 314, 325, 326, 331 (M01 routes), 332, 334, 346, 349, 351, 352,
  354, 356, 357, 358, 361, 362.
- **IMPLEMENTED — NOT VERIFIED:** none in SEC-301..363 for M01 scope.
- **NOT STARTED / BLOCKED:** SEC-001..300. The Universal Security Checklist
  is still a placeholder because the original 300-item text has not been
  received (BLK-01). It was not reconstructed or guessed, and no claim is made
  for these controls.
- **NOT APPLICABLE (M01):** SEC-363; CSRF/secure-cookie controls (no cookies,
  bearer tokens only).

## 10. Remaining risks and blockers

| ID | Risk | Severity | Status |
|---|---|---|---|
| M01-R1 | No email/SMS reset-token delivery; demo exposure flag exists and defaults off | Medium (config-dependent) | Open – owner approval needed for a local delivery channel; keep `FT_EXPOSE_RESET_TOKEN=false` in production |
| M01-R2 | Lockout/forgot timing can reveal account existence in narrow cases | Low | Accepted; generic bodies and dummy hash reduce risk |
| M01-R3 | Enabling MFA enforcement before enrollment can block admin login | Low (operational) | Documented; keep break-glass procedure |
| M01-R4 | In-memory IP login limiter resets on restart; single process only | Low | Accepted for approved single-process architecture; lockout is persisted |
| M01-R7 | No lost-MFA-device recovery flow | Low | Open – admin recreate is current path |
| M01-R8 | Owner approval of TD-M01-01/02/03/09 (DEC-012/DEC-007) pending | Process | Open – formally documented |
| M01-R9 | Production backup schedule, retention and off-device copy not set | Low (process) | Open – deployment decision; procedure and restore test complete |
| M01-R10 | SEC-001..300 baseline checklist missing (BLK-01) | Process | Open – provide original checklist before baseline mapping |

Resolved during verification: M01-R5 (scans) and M01-R6 (concurrency and
backup/restore tests). No unresolved critical or high-severity issue remains.

## 11. Final M01 status

**VERIFIED PASS** for M01 security verification scope (SEC-301..363 and the
M01 module brief), dated 2026-12-23.

Basis: all three scans executed successfully and reported 0 findings after
confirmed fixes; confirmed dependency vulnerabilities fixed and rescanned;
SQLite concurrency tests pass after race fixes; backup/restore tests pass;
password-reset security verified; full regression suite 64/64 passes; DEC-007
and DEC-012 formally documented and pending owner decision; documentation
contains actual command/test/scan evidence; no open critical or high-severity
issue.

Scope limits: SEC-001..300 baseline mapping and the overall project security
sign-off remain blocked by BLK-01 (missing original checklist). Production
reset-token delivery and scheduled production backups are owner/deployment
items. M02 was not started.
