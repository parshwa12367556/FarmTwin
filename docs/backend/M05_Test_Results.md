# M05 – Test Results (Environmental Monitoring)

| Field | Value |
|---|---|
| Document ID | M05-TEST |
| Title | M05 Environmental Monitoring Test Results |
| Version | 1.0.0 |
| Status | Implemented and tested |
| Date | 2026-12-25 |
| Test environment | Windows, Git Bash, Python 3.12.10, pytest 9.0.3, isolated temporary SQLite files |

## 1. Commands Run

```bash
cd backend
python -m pytest tests/api/test_m05_environment_api.py \
  tests/api/test_m05_environment_performance.py \
  tests/database/test_m05_environment_data_integrity.py \
  tests/security/test_m05_environment_security.py \
  tests/unit/test_m05_environment_unit.py --tb=short

python -m pytest --tb=short

python -m bandit -r app -f json -o ../docs/backend/evidence/bandit_m05_report.json
python -m pip_audit -r ../requirements.txt --timeout 5 --progress-spinner off \
  -f json -o ../docs/backend/evidence/pip_audit_m05_report.json
./.tools/gitleaks.exe dir . --config docs/backend/evidence/gitleaks.toml \
  --report-format json --report-path docs/backend/evidence/gitleaks_m05_report.json --no-banner
./.tools/gitleaks.exe git . --config docs/backend/evidence/gitleaks.toml \
  --report-format json --report-path docs/backend/evidence/gitleaks_m05_history_report.json --no-banner
```

## 2. M05 Focused Test Result

**22 passed, 0 failed, 0 skipped, 0 errors, 1 pre-existing Starlette/httpx
deprecation warning.**

| File | Tests | Coverage |
|---|---|---|
| `tests/api/test_m05_environment_api.py` | 5 | Ingest (values, partial, source, range, NaN/Inf, timestamp skew, audit rejection), auth/replay/disabled, latest/freshness/disabled/stale and M03 environment-overview + summary, history filters/pagination, thresholds and re-authentication. |
| `tests/security/test_m05_environment_security.py` | 5 | Bearer/permission checks, admin + re-auth writes, device credentials and secret hiding, cross-user/cross-device scope on M05 and M03, ingest/read rate limits. |
| `tests/database/test_m05_environment_data_integrity.py` | 5 | Migration upgrade/downgrade/re-upgrade, constraints/FKs/cascade, rollback and replay, concurrent distinct and duplicate ingest, 250-row consistent pagination. |
| `tests/api/test_m05_environment_performance.py` | 3 | Stable query counts as devices/readings grow (latest, history, M03 environment overview), bounded pagination, concurrent read consistency. |
| `tests/unit/test_m05_environment_unit.py` | 4 | Schema validation and extra-field rejection, threshold bounds, model constants, repository latest/history/scope/timestamp queries, freshness and service bounds. |

## 3. Full M01–M05 Backend Regression

```text
148 passed, 0 failed, 0 skipped, 0 errors, 1 warning in ~189 s
```

- Previous verified baseline after M04 integration: 126 passed.
- New M05 tests: 22. Total: 148 passed.
- Warning: existing `StarletteDeprecationWarning` about `httpx` in
  `fastapi/testclient.py`; no test failure.
- Existing tests updated for the new integration state (not excluded):
  - `test_m03_dashboard_api.py`: M05 is now `available` in summary; the empty
    `environment-overview` returns `integration.module == "M05"`,
    `status == "available"`, `latest_readings == []`, `total == 0`; the
    "unimplemented" loop keeps only M07/M08/M09/M10/M13/M17.
  - `test_m03_dashboard_data_integrity.py` and
    `test_m04_soil_data_integrity.py`: Alembic head is now
    `d5e1b8f3a2c4`; M03 baseline test also checks M05 tables exist and seeds
    stay unchanged.
  - `test_backup_restore.py`: restored database `current` is
    `d5e1b8f3a2c4` and a clean no-op upgrade to head passes.
- No tests were deselected or skipped.

## 4. Functional Coverage Matrix

| Requirement / acceptance item | Evidence |
|---|---|
| Approved measurements and units | `test_environment_schemas_validate_input`, `test_ingest_stores_measurements_source_and_rejections` |
| Device authentication works | `test_environment_device_auth_and_secret_hiding`, `test_ingest_auth_and_replay_rejections_store_nothing` |
| Replay protection works | `test_ingest_auth_and_replay_rejections_store_nothing`, `test_m05_concurrent_ingest_distinct_and_replayed_messages` |
| Out-of-range rejection logged (FR-M05-04) | `test_ingest_stores_measurements_source_and_rejections` (asserts `environment_reading_rejected`) |
| Latest readings work | `test_latest_history_freshness_and_m03_integration` |
| Freshness states `fresh`/`stale`/`no_data`/`disabled` | API test and `test_service_freshness_and_threshold_validation` |
| Historical readings, time filters, pagination | `test_environment_history_filters_and_pagination`, `test_m05_large_history_paginates_consistently` |
| Thresholds configuration, admin re-auth, audit | `test_environment_thresholds`, `test_environment_writes_require_admin_and_reauthentication` |
| Database migration and constraints | `test_m05_migration_upgrade_downgrade_and_reupgrade`, `test_m05_database_constraints_and_referential_integrity` |
| M03 `/dashboard/environment-overview` real data | `test_latest_history_freshness_and_m03_integration` calls the real M03 endpoint and checks values, freshness, disabled/no-data and viewer scope |
| M03 `/dashboard/summary` M05 source | Same test checks `data_sources[M05]` is `available` with real `last_updated` |
| M01 permission and scope enforcement | `test_environment_routes_require_token_and_permission`, `test_environment_object_scope_blocks_other_users`, updated M03 tests |
| Transaction rollback and session cleanup | `test_m05_failed_ingest_rolls_back_without_partial_state` |
| Performance measured | Query-count, pagination-cap and concurrent-read tests; see section 5 |

## 5. Performance Findings

- In `test_environment_query_count_does_not_grow_with_rows`, one device with
  1 reading and 26 devices with 10 readings each were compared. Latest list,
  history and M03 environment overview produced the same SELECT count for both
  admin and viewer (baseline = 26-device count, each <= 15 SELECTs); no N+1
  growth with device or row count.
- Pagination is capped at `limit <= 100`; 250 stored rows returned pages of
  100, 100 and 50 with no overlap and consistent `total = 250`.
- 12 concurrent reads across 6 threads returned identical results
  (`latest.total=10`, `history.total=5`, `overview.total=10`, freshness
  `stale`).
- 4 concurrent distinct ingests stored 4 rows; 4 concurrent identical-message
  ingests stored 1 row and returned one success plus three
  `409 replay_detected`.
- These are SQLite test-database measurements. They do not prove production
  scalability on other databases or hardware.

## 6. Security Scans and Static Checks

| Check | Result | Evidence |
|---|---|---|
| Bandit 1.9.4 | 0 issues; 10013 LOC; 0 nosec | `evidence/bandit_m05_report.json` |
| pip-audit 2.10.1 | 38 resolved dependencies, 0 vulnerabilities | `evidence/pip_audit_m05_report.json` |
| Gitleaks 8.30.1 worktree | 0 findings (~4.36 MB) | `evidence/gitleaks_m05_report.json` |
| Gitleaks 8.30.1 history | 0 findings (~2.48 MB, 20 commits) | `evidence/gitleaks_m05_history_report.json` |

No findings were suppressed. No new dependency was added.

## 7. Final Assessment

- Focused M05 tests: **PASS** (22/22).
- Full backend regression: **PASS** (148/148, 1 pre-existing warning).
- Security scans: **PASS** (Bandit 0, pip-audit 0, Gitleaks 0 in worktree and
  history).
- M05 acceptance criteria: **VERIFIED PASS** for implemented scope, with the
  documented limitations (FR-M05-03 rain-event timing, configuration-only
  thresholds, REST-only ingest, in-process rate limits, no retention policy,
  no DAST or production gate).
