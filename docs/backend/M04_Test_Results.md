# M04 – Test Results and Performance Findings

| Field | Value |
|---|---|
| Document ID | M04-TEST |
| Title | M04 Soil Monitoring Test Results and Performance Findings |
| Version | 1.0.0 |
| Status | Executed and passed |
| Date | 2026-12-25 |
| Test environment | Windows, Git Bash, Python 3.12.10, pytest 9.0.3, isolated temporary SQLite files |

## 1. Commands run

```bash
cd backend
python -m pytest tests/api/test_m04_soil_api.py \
  tests/api/test_m04_soil_performance.py \
  tests/database/test_m04_soil_data_integrity.py \
  tests/security/test_m04_soil_security.py \
  tests/unit/test_m04_soil_unit.py --tb=short -q

python -m pytest --tb=short -q
```

## 2. M04 test result

**23 passed, 0 failed** (one pre-existing Starlette/httpx deprecation warning).

| File | Tests | Coverage |
|---|---|---|
| `tests/api/test_m04_soil_api.py` | 5 | Ingest stores raw values, source, UTC time and response fields; validation, device auth, replay rejections store nothing; latest readings, calibration, stale/no_data/disabled states, dashboard soil-overview and summary M04 source, non-admin scope; history range filters and pagination; device thresholds and crop profile thresholds with partial updates, bounds validation, re-auth and audit |
| `tests/security/test_m04_soil_security.py` | 5 | 401/403 on read routes by token and permission; admin + re-auth on calibration/threshold writes and audit events; device credential checks and secret hiding; cross-user object scope (404); per-device ingest and per-user read rate limits (429 with `Retry-After`) |
| `tests/database/test_m04_soil_data_integrity.py` | 5 | Migration upgrade/downgrade/re-upgrade, head `c4d9a7e1f2b3`, seven seeded profiles with empty thresholds, unchanged M01/M02 seeds and indexes; database constraints and referential integrity (unique, range, FK, calibration SET NULL, cascade); failed ingest rollback with no partial state; concurrent ingest distinct and replayed messages; large history pagination |
| `tests/api/test_m04_soil_performance.py` | 3 | Constant query count as rows grow (1 vs 26 devices, 10 readings each, administrator and scoped viewer; ceiling 15 SELECTs); pagination caps (limit 1–100, offset >= 0); 12 concurrent soil reads consistent on 6 threads |
| `tests/unit/test_m04_soil_unit.py` | 5 | Schema validation (telemetry, thresholds, calibration; extra fields and ranges rejected); seven reference crop profiles and idempotent seeding with no invented thresholds; repository latest reading, ordered history, range filter and newest calibration; repository device scope, `latest_received_at` and empty scope; service freshness states (`fresh`, `stale`, `no_data`, `disabled`) and calibration clamping |

## 3. Full backend regression

**126 passed, 0 failed, exit code 0** (M01 + M02 + M03 + M04). The only warning
is the existing Starlette/httpx deprecation warning. No existing test was
removed or weakened. Prior baseline was 99 passed (M01+M02+M03); M04 adds 23
tests plus 4 shared security tests (`tests/security/test_security_headers_and_proxy.py`). M03 tests updated to expect `M04` data source `available` and the M04
migration head.

## 4. Functional coverage matrix

| Requirement / risk area | Result | Test(s) |
|---|---|---|
| FR-M04-01 telemetry ingest and storage | Pass | `test_ingest_stores_raw_values_source_and_utc`, `test_ingest_validation_and_replay_rejections_store_nothing` |
| FR-M04-02 latest values and time range history | Pass | `test_latest_calibration_and_stale_marking`, `test_device_history_range_filters_and_pagination`; dashboard soil-overview in the first test |
| FR-M04-03 raw and calibrated values with calibration date | Pass | `test_latest_calibration_and_stale_marking` |
| FR-M04-04 thresholds per device and per crop profile | Pass | `test_thresholds_per_device_and_crop_profiles`, `test_m04_migration_upgrade_downgrade_and_reupgrade` |
| FR-M04-05 stale marking within configurable time | Pass | `test_latest_calibration_and_stale_marking` (`fresh`, `stale`, `no_data`, `disabled`) |
| Authentication and permission per route | Pass | `test_soil_read_routes_require_token_and_permission` |
| Privileged write protection and re-authentication | Pass | `test_soil_write_routes_require_admin_and_reauthentication` |
| Device-only ingest and secret hiding | Pass | `test_soil_ingest_requires_device_credentials_and_hides_secrets` |
| Farmer isolation / object scope | Pass | `test_soil_object_scope_blocks_other_farmers` |
| Rate limits and body size | Pass | `test_soil_rate_limits_are_per_device_and_per_user`, `test_soil_pagination_caps_apply` |
| Missing data, inactive device, no fabricated values | Pass | `test_latest_calibration_and_stale_marking` |
| Replay and concurrent ingest | Pass | `test_ingest_validation_and_replay_rejections_store_nothing`, `test_m04_concurrent_ingest_distinct_and_replayed_messages` |
| Transaction rollback | Pass | `test_m04_failed_ingest_rolls_back_without_partial_state` |
| Migration upgrade/downgrade/seed integrity | Pass | `test_m04_migration_upgrade_downgrade_and_reupgrade` |
| Constraints and referential integrity | Pass | `test_m04_database_constraints_and_referential_integrity` |
| Large history pagination | Pass | `test_m04_large_history_paginates_consistently` |
| Query efficiency / no N+1 growth | Pass | `test_soil_query_count_does_not_grow_with_rows` |
| Concurrent reads | Pass | `test_concurrent_soil_reads_are_consistent` |

## 5. Performance findings

- **Query count is constant as data grows.** For `soil/latest`, device history
  and M03 soil overview, the number of SELECT statements is the same with 1
  device and with 26 devices (each with 10 readings), for both administrator
  and scoped viewer. The measured ceiling in the test is 15 SELECT statements
  per request; no per-row query pattern was found.
- **Pagination bounded:** `limit` 1–100 and `offset` >= 0 on latest and
  history. Large history (200+ rows) returned disjoint, ordered pages with the
  same total.
- **Concurrency:** 12 concurrent service calls (latest, history, crop profiles)
  on 6 reader threads returned identical results. Concurrent ingest with
  distinct message IDs stored all rows; concurrent duplicate message IDs stored
  one row and rejected the other with conflict.
- **Known performance limit:** latest readings use one batch query per page of
  devices, and M03 soil-overview returns up to 1000 accessible devices in one
  response without pagination. For a very large device fleet this response can
  grow large. No caching infrastructure was added because none is approved.

## 6. Security scans and static checks

| Tool | Version | Command / scope | Result | Evidence |
|---|---|---|---|---|
| Bandit | 1.9.4 | `python -m bandit -r app -f json -o ../docs/backend/evidence/bandit_m04_report.json` | 0 issues (8763 LOC scanned), exit 0 | `evidence/bandit_m04_report.json` |
| pip-audit | 2.10.1 | `python -m pip_audit -r ../requirements.txt --timeout 5 --progress-spinner off -f json -o ../docs/backend/evidence/pip_audit_m04_report.json` | 38 resolved dependencies (14 pinned direct + transitive), 0 known vulnerabilities, exit 0 | `evidence/pip_audit_m04_report.json` |
| Gitleaks (worktree) | 8.30.1 | `./.tools/gitleaks.exe dir . --config docs/backend/evidence/gitleaks.toml --report-format json --report-path docs/backend/evidence/gitleaks_m04_report.json --no-banner` | 0 findings (~3.86 MB scanned), exit 0 | `evidence/gitleaks_m04_report.json` |
| Gitleaks (git history) | 8.30.1 | `./.tools/gitleaks.exe git . --config docs/backend/evidence/gitleaks.toml --report-format json --report-path docs/backend/evidence/gitleaks_m04_history_report.json --no-banner` | 0 findings (~2.20 MB, 19 commits scanned), exit 0 | `evidence/gitleaks_m04_history_report.json` |

No new Python dependency was added; `requirements.txt` is unchanged from the
M01/M02/M03 verified pin set.

## 7. Final assessment

**M04 status: VERIFIED PASS for the implemented backend scope.**

No unresolved critical or high-severity M04 security issue was identified.
Automatic scans are evidence, not proof of absence of all defects. Pending or
blocked items:

- BLK-01: SEC-001..SEC-300 checklist definitions unavailable.
- MQTT broker/ACL/TLS transport and WebSocket updates (M12).
- Alert and irrigation use of thresholds (M08, M13, M17).
- Frontend soil dashboard and chart (not part of this backend task).
- Retention policy for telemetry (SEC-363, M14/M16).
