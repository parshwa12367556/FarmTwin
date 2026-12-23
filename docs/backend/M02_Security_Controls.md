# M02 – Security Controls and Evidence

| Field | Value |
|---|---|
| Document ID | M02-SEC |
| Title | M02 Robot and Device Management Security Controls |
| Version | 1.0.0 |
| Status | Implemented and tested for M02 scope |
| Date | 2026-12-23 |

## 1. Scope and baseline limitation

The FarmTwin baseline of SEC-001..SEC-300 is still unavailable in the repository
(**BLK-01**). Its original definitions were not reconstructed or guessed.
Therefore full control mapping for SEC-001..SEC-300 is **not done** and no
claim is made for those controls. This document maps the available FarmTwin
requirements SEC-301..SEC-363 that apply to M02.

Statuses used: **VERIFIED PASS** means implementation plus recorded automated
test evidence exists for the stated M02 scope. A control that belongs partly to
a later module is marked with that limit.

## 2. Control mapping

| Control | Requirement summary | M02 implementation | Evidence | Status |
|---|---|---|---|---|
| SEC-303 | Backend role check on protected routes; default deny | M01 permission dependency on all M02 user routes; admin role check in services; default deny | `test_m02_routes_require_token_and_admin_permission`, `test_only_administrator_role_can_write_even_if_permission_is_granted`, `test_m02_routes_require_token_and_admin_permission` unauthorized checks | VERIFIED PASS |
| SEC-304 | Only administrator can enable/disable devices; no privilege escalation | All M02 writes require administrator role in addition to `devices:manage`; test grants permission to operator and confirms 403 | `test_only_administrator_role_can_write_even_if_permission_is_granted`; role permission change still requires M01 re-auth | VERIFIED PASS |
| SEC-305 | Privileged device/secret changes need password re-entry | All M02 administrative writes require `current_password`; missing/wrong rejected with 403 | `test_m02_routes_require_token_and_admin_permission`, robot/device API tests | VERIFIED PASS |
| SEC-308 | Per-device unique credential; anonymous access disabled | Unique generated device ID and unique active SHA-256 secret hash per device; no shared credential | `test_device_registration_secret_once_and_updates`, `test_m02_constraints_partial_indexes_and_referential_integrity` | VERIFIED PASS (M02 record; broker anonymous/ACL is M12) |
| SEC-312 | Replay prevention | Heartbeat `message_id` unique per device; duplicate returns `409 replay_detected`; concurrent duplicate test | `test_heartbeat_auth_online_offline_replay_and_validation`, `test_concurrent_heartbeats_distinct_and_replayed_messages` | VERIFIED PASS (heartbeat scope; command/telemetry fields are M06/M12) |
| SEC-314 | Device secrets never in frontend, public files or logs | Secret returned once; schemas omit it elsewhere; audit metadata excludes it; test checks response bodies, caplog and audit rows | `test_device_registration_secret_once_and_updates`, `test_device_status_credentials_rotation_and_revocation`, `test_credential_leakage_prevention` (response/audit checks) | VERIFIED PASS |
| SEC-316 | Disabling device revokes credential or blocks messages | Deactivation revokes active credentials, releases association and blocks heartbeat with 401; audit recorded | `test_device_status_credentials_rotation_and_revocation`, audit event test | VERIFIED PASS |
| SEC-317 | Credentials per device, not hardcoded; provisioning method recorded before hardware use | Secrets generated at runtime with 256-bit random; no hardcoded credential; this workflow and implementation record document provisioning. Hardware provisioning is still pending before physical use | Code inspection, `test_device_registration_secret_once_and_updates`; workflow doc | IMPLEMENTED — NOT VERIFIED (hardware provisioning pending) |
| SEC-327 | Object access check; prevent IDOR | Robot-user assignments; non-admin list filters and 404 for unassigned objects on reads/history | `test_robot_user_assignment_controls_object_access`, `test_heartbeat_auth_online_offline_replay_and_validation` unauthorized user tests | VERIFIED PASS |
| SEC-328 | Unique IDs, foreign keys, not-null keys, value checks | Six tables with PK/FK/check constraints, unique robot/device IDs, partial unique active indexes, heartbeat message uniqueness | `test_m02_constraints_partial_indexes_and_referential_integrity`, `test_robot_registration_update_status_and_audit` | VERIFIED PASS |
| SEC-331 | Request size and rate limits | Heartbeat body limit 4 KiB; per-IP device auth and per-device+IP heartbeat sliding windows; 429 with Retry-After | `test_heartbeat_rate_limits`, config defaults, middleware | VERIFIED PASS (M02 routes; broader API limits from M01) |
| SEC-334 | Safe errors without stack traces, SQL or secrets | Generic `invalid_device_credentials` for all device auth failures; existing global safe error handlers; validation errors only field messages | `test_invalid_and_revoked_device_credentials_are_generic_and_audited`, `test_heartbeat_auth_online_offline_replay_and_validation` | VERIFIED PASS |
| SEC-351 | Audit security events: device enable/disable and changes | Append-only `auth_audit_events` records robot/device/user assignment/credential/association/auth-failure events; no secret metadata | API tests inspect audit events; `test_device_credential_rotation_and_revocation` audit blob check; `test_invalid_and_revoked_device_credentials_are_generic_and_audited` | VERIFIED PASS |
| SEC-352 | Logs contain no passwords, tokens, secrets or full device credentials | No secret logged; caplog assertions; auth failure audit has no secret | `test_device_registration_secret_once_and_updates`, `test_device_status_credentials_rotation_and_revocation` | VERIFIED PASS |
| SEC-354 | All events use UTC | All timestamps use `utcnow()` timezone-aware UTC datetimes; stored/loaded as UTC via existing helpers | Code inspection; API datetime responses; no dedicated UTC timezone test | IMPLEMENTED — NOT VERIFIED |
| SEC-355 | Secrets in ignored env; Gitleaks before phase exit | Gitleaks 8.30.1 worktree scan and git history scan run with documented config; 0 findings | `evidence/gitleaks_m02_report.json`, `evidence/gitleaks_m02_history_report.json` | VERIFIED PASS |
| SEC-356 | Pinned dependencies; Bandit and pip-audit before phase exit | No new dependencies; requirements pins unchanged; Bandit 1.9.4 0 issues; pip-audit 2.10.1 0 vulnerabilities | `evidence/bandit_m02_report.json`, `evidence/pip_audit_m02_report.json` | VERIFIED PASS |
| SEC-357 | Security regression tests for changed module | 15 M02 tests plus full 79-test backend regression pass | `M02_Test_Results.md` | VERIFIED PASS |
| SEC-358 | Backup before migrations; test restore | M01 backup/restore test updated only for new Alembic head and passes; no populated M02 backup/restore test was added; migration downgrade/upgrade tested | `test_backup_restore_consistency_and_migration_compatibility`, `test_m02_migration_upgrade_downgrade_to_m01_and_reupgrade` | PARTIAL — M02 data backup test not added |
| SEC-361 | Transaction integrity and rollback | One transaction per state change; rollback on error; failed device creation leaves no partial rows | `test_m02_transaction_rollback_leaves_no_partial_device`, association/replacement tests | VERIFIED PASS |
| SEC-362 | SQLite concurrency tested | Concurrent heartbeats (distinct and duplicate) and concurrent associations tested with temporary SQLite files; existing WAL/busy timeout tests still pass | `test_concurrent_heartbeats_distinct_and_replayed_messages`, `test_concurrent_association_keeps_one_active_link` | VERIFIED PASS |
| SEC-001..300 | Universal baseline | Definitions unavailable (BLK-01) | Not mapped; placeholder untouched | NOT MAPPED (BLK-01) |

## 3. Additional M02 security tests

- Unauthorized API access (missing token) on robot/device routes: 401.
- Operator/viewer write attempts: 403.
- Invalid device credentials, mismatched header device ID, revoked credential
  and inactive device: generic 401 with audit.
- Duplicate robot/device identifiers: database unique constraints reject.
- Unauthorized robot-device association and user assignment: 403/404.
- Invalid heartbeat bodies, unknown fields, stale timestamp and replay: 422/409.
- Credential leakage checks across responses, logs and audit metadata.
- Permission enforcement even when `devices:manage` is granted to operator.

## 4. Residual risks and limitations

1. **BLK-01:** SEC-001..300 mapping cannot be completed until the original
   checklist text is available.
2. **MQTT integration not started:** device credential records exist, but broker
   accounts, ACLs, TLS and MQTT message authentication are M12 work (pending).
   Until M12 is implemented, a valid device secret grants heartbeat access only
   to these REST endpoints, not to an MQTT broker.
3. **Rate limits are in-process:** suitable for the approved single-process
   backend; they reset on restart and do not coordinate across processes.
4. **No background offline monitor:** offline state is computed on read; alert
   generation for disconnections is M12/M13 work.
5. **Heartbeat history growth:** no automatic retention/pruning is added in M02;
   configurable retention is a later cross-cutting task (SEC-349/SEC-363).
6. **Device timestamp optional:** skew is enforced only when the device supplies
   a timestamp; `message_id` replay protection and server receive time are
   always enforced.
7. **Hardware provisioning:** the method for loading each per-device secret into
   ESP32 firmware must be recorded and tested before physical hardware use
   (SEC-317).
8. **M02 data backup:** no M02-populated backup/restore test was added; existing
   M01 backup compatibility test passes with the new head revision.
