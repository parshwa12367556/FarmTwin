# M02 – Test Results and Security Scan Evidence

| Field | Value |
|---|---|
| Document ID | M02-TEST |
| Title | M02 Robot and Device Management Test Results |
| Version | 1.0.0 |
| Status | Final test run passed |
| Date | 2026-12-23 |

## 1. Test environment

- Python 3.12.10 on Windows (Git Bash).
- SQLite temporary database files per test via existing `conftest.py`.
- Test command from `backend/`: `python -m pytest -q`.
- No existing test was removed. One M01 backup/restore assertion was updated
  from the old M01 head revision to the new head revision after the M02
  migration was added; the test still checks clean migration to head.

## 2. Full regression result

| Suite | Result |
|---|---|
| Full backend suite | **79 passed, 0 failed**, exit code 0 |
| M01 tests | 64 tests retained and passing |
| M02 tests | 15 tests passing |

One non-failing warning remains: Starlette `TestClient` deprecation notice for
`httpx`/`httpx2`. It is pre-existing and not caused by M02.

## 3. M02 tests executed

### Functional API tests (`backend/tests/api/test_m02_robots_devices_api.py`)

| Test | Coverage |
|---|---|
| `test_robot_registration_update_status_and_audit` | Unauthenticated/operator/viewer denial, missing/wrong re-auth, robot registration with generated ID, list/detail/update, operational status, deactivate, object denial, audit events |
| `test_robot_user_assignment_controls_object_access` | Assign/duplicate/remove user, admin-only user list, viewer access to assigned robot/device/status/history, denial after removal |
| `test_device_registration_secret_once_and_updates` | Device registration, one-time secret, hashed storage check, no secret in later responses/logs, config update, unsafe/large config rejection, credential metadata |
| `test_device_status_credentials_rotation_and_revocation` | Deactivation releases association and revokes credential, heartbeat blocked, reactivation, rotation rejects old secret and accepts new, metadata list, revocation/idempotency, no secret in logs/audit |
| `test_association_secure_replacement_and_history` | Unauthorized association denial, duplicate active association rejection, atomic replacement, release reason/history, robot deactivation releases associations, manual release, 404 cases |
| `test_heartbeat_auth_online_offline_replay_and_validation` | New device offline, missing/wrong/mismatched credentials, valid heartbeat online/firmware/last-seen, replay 409 without state change, invalid body/extra field/stale timestamp, timeout offline, new heartbeat online |
| `test_heartbeat_rate_limits` | 429 with Retry-After after configured device auth limit |

### Security tests (`backend/tests/security/test_m02_security.py`)

| Test | Coverage |
|---|---|
| `test_m02_routes_require_token_and_admin_permission` | Missing token 401 on M02 routes; operator/viewer write denial on all route groups; missing/wrong admin re-auth |
| `test_only_administrator_role_can_write_even_if_permission_is_granted` | Grants `devices:manage` to operator via M01 route; M02 still rejects operator writes due administrator role rule (SEC-304) |
| `test_invalid_and_revoked_device_credentials_are_generic_and_audited` | Unknown device ID, wrong secret, revoked credential and missing headers return same generic 401; audit events contain no secret |

### Database tests (`backend/tests/database/test_m02_database.py`)

| Test | Coverage |
|---|---|
| `test_m02_migration_upgrade_downgrade_to_m01_and_reupgrade` | Upgrade creates M02 tables/partial unique indexes; M01 permission counts unchanged; downgrade to M01 leaves M01 tables; re-upgrade succeeds |
| `test_m02_constraints_partial_indexes_and_referential_integrity` | Duplicate robot/device ID, FK violation, one active association, one active credential, heartbeat message uniqueness per device, restricted delete |
| `test_m02_transaction_rollback_leaves_no_partial_device` | Failed device creation leaves no Device row |
| `test_concurrent_heartbeats_distinct_and_replayed_messages` | Four concurrent distinct heartbeats all succeed; four concurrent identical message IDs give one success and three `409 replay_detected` |
| `test_concurrent_association_keeps_one_active_link` | Concurrent associations for one device to two robots leave exactly one active association |

## 4. Security scans and static checks

| Tool | Version | Command / scope | Result | Evidence |
|---|---|---|---|---|
| Bandit | 1.9.4 | `bandit -r app -f json -o ../docs/backend/evidence/bandit_m02_report.json` | 0 issues, exit 0 | `evidence/bandit_m02_report.json` |
| pip-audit | 2.10.1 | `pip-audit -r ../requirements.txt --disable-pip --no-deps --timeout 5 --progress-spinner off -f json -o ../docs/backend/evidence/pip_audit_m02_report.json` | 14 pinned requirements audited, 0 known vulnerabilities, exit 0 | `evidence/pip_audit_m02_report.json` |
| Gitleaks (worktree) | 8.30.1 | `gitleaks dir . --config docs/backend/evidence/gitleaks.toml ...` | 0 findings, exit 0 | `evidence/gitleaks_m02_report.json` |
| Gitleaks (git history) | 8.30.1 | `gitleaks git . --config docs/backend/evidence/gitleaks.toml ...` | 0 findings, exit 0 (9 commits scanned) | `evidence/gitleaks_m02_history_report.json` |

Notes:

- An initial Gitleaks worktree scan flagged a test string
  `wrong-secret` / `msg-wrong-secret-0001` as `generic-api-key`. It was a false
  positive in a test literal; the test text was renamed and the rescan had 0
  findings. No allowlist was added for project test code.
- pip-audit was run directly on the pinned requirements file with
  `--disable-pip --no-deps`; the default resolver path timed out on the local
  network during this session, and this direct-mode run completed cleanly.
- No new dependency was added by M02; `requirements.txt` is unchanged from the
  verified M01 pin set.

## 5. Final assessment

No unresolved critical or high-severity issue was identified in the M02
implemented scope. The automatic scans are evidence, not proof of absence of all
defects. Baseline SEC-001..SEC-300 remains blocked by BLK-01.
