# M05 – Security Controls and Verification

| Field | Value |
|---|---|
| Document ID | M05-SEC |
| Title | M05 Environmental Monitoring Security Controls and Verification |
| Version | 1.0.0 |
| Status | Implemented and tested |
| Date | 2026-12-25 |

## 1. Control Mapping

M05 reuses the existing FarmTwin security architecture (M01 authentication,
RBAC/object scope, audit, rate limits, body-size middleware, proxy trust,
safe errors, SQLAlchemy). The table maps M05 behaviour to the project
security-control set. Controls not listed here are owned by M01–M04 or remain
their existing status in `docs/15_Security_and_Privacy/03_SECURITY_CONTROL_REGISTER.csv`;
this table does not claim that every control is verified.

| Control | Requirement | M05 implementation | Evidence | Status |
|---|---|---|---|---|
| SEC-303 | Backend permission check on every protected route; default deny | `dashboard:view` on latest/threshold GET, `history:view` on history, `settings:manage` on threshold PUT; ingest needs device credentials only | `test_environment_routes_require_token_and_permission` | VERIFIED PASS |
| SEC-304 | Only administrator changes privileged settings | Threshold PUT requires administrator role through `require_admin_with_reauth` | `test_environment_writes_require_admin_and_reauthentication` | VERIFIED PASS |
| SEC-305 | Privileged actions require password re-entry | `current_password` required; missing 422, wrong 403 `reauthentication_failed` | `test_environment_writes_require_admin_and_reauthentication`, `test_environment_thresholds` | VERIFIED PASS |
| SEC-311 | Validate telemetry schema, fields, units, ranges, size and rate | Strict schema (extra fields forbidden, finite numbers), fixed units, schema version, DHT22 ranges, rain state, timestamp skew, source rules, body limit 413, ingest/read limits 429 | `test_ingest_stores_measurements_source_and_rejections`, `test_environment_device_auth_and_secret_hiding`, `test_environment_rate_limits` | VERIFIED PASS for REST ingest; MQTT transport pending M12 |
| SEC-312 | Replay prevention: duplicate `msg_id` stored once | Unique `(device_id, message_id)`; replay returns 409 and stores nothing; replay audit event recorded; concurrency test shows one row under simultaneous duplicate submissions | `test_ingest_auth_and_replay_rejections_store_nothing`, `test_m05_concurrent_ingest_distinct_and_replayed_messages` | VERIFIED PASS for REST ingest |
| SEC-314 | Device secrets and tokens never in responses or logs | M05 never returns device secret, hashes, configuration, metadata, tokens or passwords; auth errors are generic; audit metadata has only public device ID, message ID, reason or changed field names | `test_environment_device_auth_and_secret_hiding` | VERIFIED PASS |
| SEC-325 | Parameterized SQLAlchemy queries only | `environment_repo` uses SQLAlchemy expressions with bound parameters; no raw SQL | Code inspection | VERIFIED PASS |
| SEC-326 | Validate every request; 4xx with no state change | Schema and service validation; invalid/replayed ingest stores no reading and does not update device last-seen | API, unit and data-integrity tests | VERIFIED PASS |
| SEC-327 | Object access check on every route (no IDOR) | Device routes use M02 `ensure_device_access`; latest list and M03 overview are scoped to assigned robots; out-of-scope returns 404/absent from list | `test_environment_object_scope_blocks_other_users` | VERIFIED PASS |
| SEC-328 | Database constraints: unique message per device, FKs, value checks | Unique `(device_id, message_id)`, unique threshold per device, FKs with cascade/set null, range, rain, source, at-least-one and min<=max checks | `test_m05_database_constraints_and_referential_integrity` | VERIFIED PASS |
| SEC-331 | Request size and rate limits | Root body-size middleware applies the M05 telemetry body limit for Content-Length and chunked bodies; ingest per device+IP, read per user; client IP from socket peer unless peer is in `FT_TRUSTED_PROXY_IPS`; 429 includes `Retry-After` | `test_environment_rate_limits`, shared proxy/body middleware tests | VERIFIED PASS |
| SEC-334 | Safe errors without stack traces, SQL, secrets or internal IDs | Shared M01 handlers; device auth returns only `invalid_device_credentials`; replay/validation errors use safe shapes | Security/API tests and code inspection | VERIFIED PASS |
| SEC-341 | Device authentication uses device credentials, not user bearer tokens | M05 requires `X-Device-Id` matching the path and `X-Device-Secret`; bearer tokens get 401; active credential and active device status required; missing and bad credentials run through constant-time dummy-hash verification | `test_environment_device_auth_and_secret_hiding`, `test_ingest_auth_and_replay_rejections_store_nothing` | VERIFIED PASS |
| SEC-343 | Measured/simulated label set by sender and preserved | Source label stored as sent after device-type rule: simulator must send `simulated`, rover must send `measured`; others may send either | `test_ingest_stores_measurements_source_and_rejections` | VERIFIED PASS (backend rule); MQTT/Twin part pending M11/M12 |
| SEC-351 | Log security and settings events | Audit events: `device_auth_failed`, `environment_reading_rejected`, `environment_telemetry_replayed`, `environment_device_thresholds_updated` | API/security tests and audit assertions | VERIFIED PASS |
| SEC-352 | Logs contain no passwords, tokens, secrets or full device credentials | Audit metadata contains only public device ID, message ID, reason, changed field names or IP/user agent where M01 provides them; no secret or password | Code inspection; security tests | VERIFIED PASS |
| SEC-354 | All events and responses use UTC | `utcnow`/`ensure_utc` used for recorded/received/generated/updated times; responses end in `Z` | API/unit tests; code inspection | VERIFIED PASS |
| SEC-355 | Secret scan with Gitleaks before phase exit | Gitleaks 8.30.1 worktree and git-history scans: 0 findings | `evidence/gitleaks_m05_report.json`, `evidence/gitleaks_m05_history_report.json` | VERIFIED PASS |
| SEC-356 | Pinned dependencies; Bandit and pip-audit before phase exit | No new dependency; Bandit 1.9.4: 0 issues (10013 LOC); pip-audit 2.10.1: 38 resolved dependencies, 0 vulnerabilities | `evidence/bandit_m05_report.json`, `evidence/pip_audit_m05_report.json` | VERIFIED PASS |
| SEC-357 | Security regression tests for changed module | 22 M05 tests plus M01–M04 regression; full backend suite 148 passed | `M05_Test_Results.md` | VERIFIED PASS |
| SEC-358 | Backup before migrations; test restore | M05 migration upgrade/downgrade/re-upgrade test passes; M04 downgrade test now ends at M05 head; backup/restore test passes with new head | `test_m05_migration_upgrade_downgrade_and_reupgrade`, `test_backup_restore.py` | VERIFIED PASS (test database; manual backup before a real upgrade still required) |
| SEC-361 | SQLite foreign keys on; transaction integrity | Shared M01 engine enables foreign keys; failed ingest rolls back without reading or device state change; duplicate handling is atomic | `test_m05_failed_ingest_rolls_back_without_partial_state` | VERIFIED PASS |
| SEC-362 | WAL, busy timeout, concurrent read/write safety | Shared M01 database setup; concurrent ingest and duplicate-message concurrency tested; concurrent reads return consistent results | `test_m05_concurrent_ingest_distinct_and_replayed_messages`, `test_concurrent_environment_reads_are_consistent` | VERIFIED PASS |
| SEC-363 | Retention and archival policy for high-volume telemetry | Not implemented in M05; environmental readings are kept indefinitely until a retention policy is defined (M14/M16) | Code inspection | OPEN (pending M14/M16 policy) |

## 2. Authorization Matrix

| Route | administrator | operator / viewer with required permission | No token | Wrong permission |
|---|---|---|---|---|
| `POST /devices/{id}/environment-telemetry` | 401 (needs device headers, not bearer) | 401 (needs device headers) | 401 | 401 |
| `GET /environment/latest` | 200, all devices | 200, devices on assigned robots | 401 | 403 |
| `GET /devices/{id}/environment/readings` | 200 | 200 for accessible device; 404 for other device | 401 | 403 |
| `GET /devices/{id}/environment/thresholds` | 200 | 200 for accessible device; 404 for other device | 401 | 403 |
| `PUT /devices/{id}/environment/thresholds` | 200 with correct `current_password`; 403 wrong password; 422 missing password | 403 | 401 | 403 |

M03 `/dashboard/environment-overview` and `/dashboard/summary` apply the same
M01 permission and M02 robot/device scope; M03 security and M05 tests check
out-of-scope devices are absent.

## 3. Sensitive Data Filtering

- Device secrets are shown once at M02 registration/rotation. M05 responses
  never include a secret, secret hash, configuration JSON, metadata JSON,
  token or password field.
- Device authentication failures are generic and do not disclose which check
  failed. The security test verifies error bodies do not contain the secret
  or tracebacks.
- Threshold update audit metadata contains only the public device ID and
  changed field names.
- M05 responses expose only public device IDs, robot UIDs, sensor values,
  timestamps, freshness and configuration thresholds.

## 4. Residual Risks and Limits

1. **In-process rate limits:** reset on restart and are not shared across
   processes. The approved deployment is one backend process.
2. **REST ingest only:** MQTT broker authentication, ACL, TLS and topic
   isolation (SEC-308..313, SEC-344 broker part) are pending M12.
3. **No retention policy (SEC-363):** readings grow without automatic cleanup
   until M14/M16 defines retention.
4. **Thresholds are configuration only:** no alert/command path exists yet
   (M13/M17/M06/M08), so no threshold-driven action is verified.
5. **NO rainfall amount and no rain-event tracking:** FR-M05-03 (Should) is
   not implemented; the approved rain sensor reports state only.
6. **Scanners are evidence, not proof:** Bandit, pip-audit and Gitleaks found
   no issues in this run; they do not prove absence of all defects. DAST is
   not run and no production deployment gate exists.
7. **Shared control register:** M05 rows were added to the M01–M05 project
   mapping in the 300-control register; controls owned by other modules keep
   their previous status. Module tests do not verify unrelated controls.
