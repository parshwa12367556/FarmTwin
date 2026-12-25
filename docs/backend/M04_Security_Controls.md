# M04 – Security Controls and Verification

| Field | Value |
|---|---|
| Document ID | M04-SEC |
| Title | M04 Soil Monitoring Security Controls and Verification |
| Version | 1.0.0 |
| Status | Implemented and tested |
| Date | 2026-12-24 |

## 1. Control mapping

| Control | Requirement | M04 implementation | Evidence | Status |
|---|---|---|---|---|
| SEC-303 | Backend role check on every protected route; default deny | `require_permission` on every M04 route (`dashboard:view`, `history:view`, `settings:manage`); device ingest requires device credentials | `test_soil_read_routes_require_token_and_permission`, `test_soil_ingest_requires_device_credentials_and_hides_secrets` | VERIFIED PASS |
| SEC-304 | Only administrator can change privileged settings | Calibration and threshold writes require administrator role | `test_soil_write_routes_require_admin_and_reauthentication` | VERIFIED PASS |
| SEC-305 | Privileged actions need password re-entry | Admin writes call `require_admin_with_reauth` with `current_password`; missing password 422, wrong password 403 | Same test | VERIFIED PASS |
| SEC-311 | Validate incoming telemetry schema, fields, ranges, size and rate | Strict schema (extra fields forbidden), schema version, ranges, timestamp skew, body size 413, per-device+IP rate limit 429 | `test_ingest_validation_and_replay_rejections_store_nothing`, `test_soil_rate_limits_are_per_device_and_per_user` | VERIFIED PASS for REST ingest; MQTT transport pending M12 |
| SEC-312 | Replay prevention: telemetry `msg_id` duplicates stored once | Unique `(device_id, message_id)`; replay returns 409 and stores nothing; audit event recorded | `test_ingest_validation_and_replay_rejections_store_nothing`, `test_m04_concurrent_ingest_distinct_and_replayed_messages` | VERIFIED PASS for REST ingest; command replay is M06/M12/M08 |
| SEC-314 | Device secrets and tokens never in responses or logs | Responses never include secret, hash, configuration, metadata, token or password fields; ingest errors return generic body | `test_soil_ingest_requires_device_credentials_and_hides_secrets` | VERIFIED PASS |
| SEC-325 | Parameterized SQLAlchemy queries only | `soil_repo` uses SQLAlchemy expressions with bound parameters; no raw SQL | Code inspection | VERIFIED PASS |
| SEC-326 | Validate every request; 4xx with no state change | Pydantic schemas and service checks; invalid ingest stores nothing | API and data integrity tests | VERIFIED PASS |
| SEC-327 | Object access check on every route (no IDOR) | Device path routes use `ensure_device_access`; latest list is scoped to assigned robots; out-of-scope returns 404 | `test_soil_object_scope_blocks_other_farmers` | VERIFIED PASS |
| SEC-328 | Database constraints: unique `msg_id` per device, keys, foreign keys, value checks | Unique `(device_id, message_id)`, FKs, range and min<=max checks | `test_m04_database_constraints_and_referential_integrity` | VERIFIED PASS |
| SEC-331 | Request size and rate limits | Root body-size middleware applies soil telemetry body limit (Content-Length and chunked); per-device/IP ingest and per-user read rate limits with `Retry-After`. Client IP comes from the socket peer unless the peer is in `FT_TRUSTED_PROXY_IPS`, so `X-Forwarded-For` spoofing cannot bypass limits | `test_soil_rate_limits_are_per_device_and_per_user`; `test_security_headers_and_proxy.py`; body-size middleware tests | VERIFIED PASS |
| SEC-334 | Safe errors without stack traces, SQL, secrets or internal IDs | Shared M01 handlers; device auth errors are generic | Security tests; code inspection | VERIFIED PASS |
| SEC-343 | Measured/simulated label set by sender and kept | Source label is stored; simulator cannot send `measured`; rover cannot send `simulated` | `test_ingest_validation_and_replay_rejections_store_nothing` | VERIFIED PASS (backend rule); MQTT/Twin part pending M11/M12 |
| SEC-344 | Simulated mode cannot silently control hardware; device identity separated | Each device has its own ID and credential; simulator source rule enforced; backend commands (M06/M08/M12) do not exist yet | `test_ingest_validation_and_replay_rejections_store_nothing`; code inspection | PARTIAL (M04 ingest rule verified; broker ACL and commands pending M12/M06/M08) |
| SEC-351 | Log security/settings events | Audit events: `device_auth_failed`, `soil_telemetry_replayed`, `soil_calibration_configured`, `soil_device_thresholds_updated`, `soil_crop_profile_updated` | `test_soil_write_routes_require_admin_and_reauthentication`; audit assertions in API tests | VERIFIED PASS |
| SEC-352 | Logs contain no passwords, tokens, secrets or full device credentials | Audit metadata holds only device public ID, message ID, calibrated date, changed field names, crop code; no secret or password | Code inspection; security tests | VERIFIED PASS |
| SEC-354 | All events use UTC | `ensure_utc`/`utcnow` used for stored and returned times; responses end in `Z` | API tests; code inspection | VERIFIED PASS |
| SEC-355 | Secret scan with Gitleaks before phase exit | Gitleaks 8.30.1 worktree (3.86 MB) and git history (2.20 MB, 19 commits): 0 findings | `evidence/gitleaks_m04_report.json`, `evidence/gitleaks_m04_history_report.json` | VERIFIED PASS |
| SEC-356 | Pinned dependencies; Bandit and pip-audit before phase exit | No new dependency; Bandit 1.9.4: 0 issues (8763 LOC); pip-audit 2.10.1: 38 resolved dependencies, 0 vulnerabilities | `evidence/bandit_m04_report.json`, `evidence/pip_audit_m04_report.json` | VERIFIED PASS |
| SEC-357 | Security regression tests for changed module | 23 M04 tests plus 4 shared security tests and full backend regression 126 tests pass | `M04_Test_Results.md` | VERIFIED PASS |
| SEC-358 | Backup before migrations; test restore | Migration upgrade/downgrade/re-upgrade test passes; existing M01 backup/restore tests pass in full regression | `test_m04_migration_upgrade_downgrade_and_reupgrade`, `test_backup_restore.py` | VERIFIED PASS (test database; manual backup before a real upgrade still required) |
| SEC-361 | SQLite foreign keys on; transaction integrity | Shared M01 engine enables foreign keys; ingest and writes commit once; failed ingest leaves no partial state | `test_m04_failed_ingest_rolls_back_without_partial_state` | VERIFIED PASS |
| SEC-362 | WAL, busy timeout, concurrent read/write safety | Shared M01 database setup; concurrent ingest and concurrent reads tested without lock errors or lost rows | `test_m04_concurrent_ingest_distinct_and_replayed_messages`, `test_concurrent_soil_reads_are_consistent` | VERIFIED PASS |
| SEC-363 | Retention and archival policy for high-volume telemetry | Not implemented in M04; soil readings are kept indefinitely until a retention policy is defined (M14/M16) | Code inspection | OPEN (pending M14/M16 policy) |

## 2. Authorization matrix

| Route | administrator | operator / viewer with required permission | No token | Wrong permission |
|---|---|---|---|---|
| `POST /devices/{id}/soil-telemetry` | 401 (needs device headers, not bearer) | 401 (needs device headers) | 401 | 401 |
| `GET /soil/latest`, `GET /soil/crop-profiles` | 200, all devices / profiles | 200, assigned-robot devices only | 401 | 403 |
| `GET /devices/{id}/soil/readings` | 200 | 200 for accessible device; 404 for other device | 401 | 403 |
| `GET /devices/{id}/soil/calibration`, `/thresholds` | 200 | 200 for accessible device; 404 for other device | 401 | 403 |
| `POST /calibration`, `PUT /thresholds` (device and crop) | 200 with correct `current_password`; 403 wrong password; 422 missing password | 403 | 401 | 403 |

## 3. Sensitive data filtering

- Device secret is shown once at M02 registration/rotation; M04 never returns
  it or any hash, `configuration_json`, `metadata_json`, token or password
  field.
- Error bodies are generic. Device authentication failures do not reveal
  which check failed.
- Threshold/crop audit metadata contains only public device ID, crop code and
  changed field names.
- Calibration responses omit user IDs and internal database IDs.

## 4. Residual risks and limits

1. **BLK-01:** SEC-001..SEC-300 checklist definitions are unavailable; full
   mapping is not done.
2. **In-process rate limits:** reset on restart and are not shared across
   processes. The approved deployment is one backend process.
3. **REST ingest only:** MQTT broker authentication, ACL, TLS and topic
   isolation (SEC-308..313) are M12. SEC-344 broker isolation is pending M12.
4. **No retention policy (SEC-363):** soil readings grow without automatic
   cleanup. A configurable retention policy is M14/M16 work.
5. **Calibration/thresholds not used for alerts or irrigation yet:** M08, M13
   and M17 do not exist, so no command or alert is triggered by thresholds.
6. **Automatic scanners are evidence, not proof:** Bandit, pip-audit and
   Gitleaks found no issues in this run, but they do not prove absence of all
   defects.
