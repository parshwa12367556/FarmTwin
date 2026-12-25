# M04 – Implementation Record and Final Report

| Field | Value |
|---|---|
| Document ID | M04-REC |
| Title | M04 Soil Monitoring Implementation Record and Final Report |
| Version | 1.0.0 |
| Status | Implemented and tested — VERIFIED PASS for M04 backend scope |
| Date | 2026-12-25 |
| Module | M04 Soil Monitoring (backend only) |

## 1. Files inspected

M01/M02/M03 code and documentation, including:

- `backend/app/main.py`, `app/core/{config,exceptions,rate_limit,cookies,security}.py`
- `backend/app/database/{base,session}.py`, `app/permissions/*`
- `backend/app/models/*`, `app/repositories/{device,robot,audit,dashboard,soil}_repo.py`
- `backend/app/services/{device,robot,heartbeat,audit,reauthentication,dashboard,soil}_service.py`
- `backend/app/modules/{m01_auth,m02_devices,m03_dashboard}/router.py`
- `backend/app/schemas/{common,auth,dashboard,robot,device}.py`
- `backend/tests/conftest.py`, M01/M02/M03 API, security, database and performance tests
- `backend/migrations/versions/*.py`, `backend/migrations/env.py`, `backend/README.md`
- `docs/backend/M01_*.md`, `M02_*.md`, `M03_*.md`
- `docs/02_Requirements/FT-DOC-07_Requirements_Specification.md` (FR-M04-01..05)
- `docs/15_Security_and_Privacy/02_FARMTWIN_SECURITY_REQUIREMENTS.md`
- `docs/00_Project_Management/07_Development_Phases.md`
- `.env.example`, `requirements.txt`, `pytest.ini`, `.gitignore`

## 2. Files created and modified

### Created

| Area | Files |
|---|---|
| Models | `backend/app/models/soil.py` |
| Migration | `backend/migrations/versions/c4d9a7e1f2b3_m04_soil_monitoring.py` |
| API module | `backend/app/modules/m04_soil/__init__.py`, `router.py` |
| Schemas | `backend/app/schemas/soil.py` |
| Service | `backend/app/services/soil_service.py` |
| Repository | `backend/app/repositories/soil_repo.py` |
| Tests | `backend/tests/api/test_m04_soil_api.py`, `backend/tests/api/test_m04_soil_performance.py`, `backend/tests/security/test_m04_soil_security.py`, `backend/tests/database/test_m04_soil_data_integrity.py`, `backend/tests/unit/test_m04_soil_unit.py` |
| Documentation | `docs/backend/M04_Module_Specification.md`, `M04_Technical_Architecture.md`, `M04_API.md`, `M04_Database_Design.md`, `M04_Security_Controls.md`, `M04_Test_Results.md`, `M04_Implementation_Record.md` |
| Evidence | `docs/backend/evidence/bandit_m04_report.json`, `pip_audit_m04_report.json`, `gitleaks_m04_report.json`, `gitleaks_m04_history_report.json` |

### Modified

| File | Change |
|---|---|
| `backend/app/main.py` | Mount M04 router under `/api/v1`; OpenAPI version `0.4.0`; soil telemetry body-size limit path; description updated |
| `backend/app/models/__init__.py` | Import M04 models |
| `backend/app/core/config.py` | Add four `soil_*` settings |
| `backend/app/core/rate_limit.py` | Add `soil_ingest_rate_limiter`, `soil_read_rate_limiter` and enforce functions |
| `backend/app/services/audit_service.py` | Allow four M04 audit event types |
| `backend/app/schemas/common.py` | Shared UTC datetime helper adjustment used by soil schemas |
| `backend/app/schemas/dashboard.py` | Soil overview item now includes raw/calibrated values, calibration date and freshness |
| `backend/app/services/dashboard_service.py` | `/dashboard/soil-overview` reads M04 data; summary lists M04 as `available` with `last_updated` |
| `backend/tests/conftest.py` | Reset soil limiters; seed crop profiles; soil test settings |
| `backend/tests/api/test_m03_dashboard_api.py` | Expect M04 status `available` and empty dataset |
| `backend/tests/database/test_m03_dashboard_data_integrity.py` | Expect M04 migration head and soil tables |
| `backend/tests/database/test_backup_restore.py` | Include M04 tables in backup/restore baseline |
| `docs/backend/M03_API.md`, `M03_Module_Specification.md`, `M03_Technical_Architecture.md`, `M03_Database_Design.md`, `M03_Test_Results.md`, `M03_Implementation_Record.md`, `M03_Security_Controls.md` | Reflect M04 soil-overview integration, migration head and regression count |
| `backend/README.md` | Add M04 overview, settings, migration head and docs list |
| `.env.example` | Add M04 settings (already present in the committed work, verified complete) |

No new Python package was added; `requirements.txt` was not changed. No
frontend file was changed. M01/M02 business logic, models and endpoints were
not modified.

## 3. API endpoints implemented

| Method | Path | Access |
|---|---|---|
| POST | `/api/v1/devices/{device_id}/soil-telemetry` | Device headers `X-Device-Id`, `X-Device-Secret` |
| GET | `/api/v1/soil/latest` | `dashboard:view` |
| GET | `/api/v1/devices/{device_id}/soil/readings` | `history:view` |
| GET | `/api/v1/devices/{device_id}/soil/calibration` | `dashboard:view` |
| POST | `/api/v1/devices/{device_id}/soil/calibration` | `settings:manage`, admin, re-auth |
| GET | `/api/v1/devices/{device_id}/soil/thresholds` | `dashboard:view` |
| PUT | `/api/v1/devices/{device_id}/soil/thresholds` | `settings:manage`, admin, re-auth |
| GET | `/api/v1/soil/crop-profiles` | `dashboard:view` |
| PUT | `/api/v1/soil/crop-profiles/{crop_code}/thresholds` | `settings:manage`, admin, re-auth |

Details are in `M04_API.md`.

## 4. Database changes and migrations

- New revision `c4d9a7e1f2b3` (down_revision `b8e4f1c2a9d7`) creates
  `soil_readings`, `soil_calibrations`, `soil_thresholds`, `soil_crop_profiles`
  with constraints and indexes.
- Migration seeds seven approved crop profiles with NULL thresholds.
- Downgrade drops only the four M04 tables; re-upgrade succeeds.
- M01/M02 tables, constraints, indexes and seeds are unchanged (19 permissions,
  30 role-permission mappings).
- Backup/restore tests include the M04 tables.
- DB details are in `M04_Database_Design.md`.

## 5. Module integration details

| Module | Integration |
|---|---|
| M01 | Bearer auth, permissions (`dashboard:view`, `history:view`, `settings:manage`), admin password re-auth, audit table, error handlers, rate-limit pattern, database WAL/FK setup |
| M02 | Devices, device credentials and secret verification, clock-skew setting, active robot associations, user robot assignments, object access |
| M03 | `/dashboard/soil-overview` returns M04 latest readings, calibration and freshness; `/dashboard/summary` lists M04 `available` with `last_updated` |
| M04 crop profiles | Seven seeded crops with optional thresholds |
| M05, M07, M08, M09, M10, M13, M17 | Not implemented; M03 returns `not_integrated` |
| M12 | No MQTT broker, ACL, TLS or WebSocket; M04 ingest is REST only |

## 6. Security controls implemented

- Permission guard on every route; default deny.
- Device-only ingest with active credential, hashed secret check, constant-time
  compare and unknown-device dummy hash; failures audited as
  `device_auth_failed`.
- Object scope: non-admin reads limited to active devices on assigned robots;
  out-of-scope device paths return 404.
- Admin + current-password re-auth for calibration and threshold writes.
- Strict input validation: schema version, message ID, ranges, timestamp skew,
  source rule by device type, extra fields forbidden.
- Replay prevention with unique `(device_id, message_id)` and 409 response.
- Raw and calibrated values stored separately with calibration reference;
  calibration clamped to physical range.
- Rate limits per device+IP for ingest and per user for reads; body size limit
  for telemetry.
- Audit events for calibration, device thresholds, crop thresholds, replay and
  device auth failure; no secret or password in metadata.
- UTC timestamps; parameterized queries only; safe generic errors.
- Detailed mapping and residual risks are in `M04_Security_Controls.md`.
- SEC-001..SEC-300 remains blocked by BLK-01 and is not marked as verified.

## 7. Tests executed and results

| Suite | Result |
|---|---|
| M04 focused tests (5 files) | **23 passed, 0 failed** |
| Full backend regression (M01 + M02 + M03 + M04) | **126 passed, 0 failed, exit 0** |
| API tests | Passed (ingest, validation, replay, latest, calibration, stale/no_data/disabled, history, thresholds, M03 soil-overview) |
| Unit tests | Passed (schema validation, crop reference data, repository queries and scope, service freshness and calibration clamping) |
| Security tests | Passed (401/403, admin re-auth, device auth, secret hiding, object scope, rate limits) |
| Data integrity tests | Passed (migration upgrade/downgrade, constraints, rollback, concurrent ingest, large history) |
| Performance tests | Passed (constant query count, pagination caps, concurrent reads) |

The only warning is the pre-existing Starlette/httpx deprecation warning. No
existing test was removed or weakened.

## 8. Security scan results

| Tool | Version | Result |
|---|---|---|
| Bandit | 1.9.4 | 0 issues (8763 LOC), exit 0 |
| pip-audit | 2.10.1 | 38 resolved dependencies (14 pinned direct + transitive), 0 vulnerabilities, exit 0 |
| Gitleaks worktree | 8.30.1 | 0 findings (~3.86 MB), exit 0 |
| Gitleaks git history | 8.30.1 | 0 findings (~2.20 MB, 19 commits), exit 0 |

Evidence is in `docs/backend/evidence/*_m04*.json`.

## 9. Known limitations and pending dependencies

1. **BLK-01:** SEC-001..SEC-300 checklist definitions are unavailable; full
   control mapping is not done.
2. **MQTT transport (M12):** telemetry is REST only; broker ACL, TLS and topic
   isolation are pending.
3. **Thresholds not yet used for actions:** irrigation and alerts come from
   M08, M13 and M17.
4. **No retention policy (SEC-363):** soil readings are kept until M14/M16
   define retention.
5. **Frontend soil dashboard and chart** are not part of this backend task.
6. **M03 soil-overview has no pagination:** it returns all accessible devices
   (up to 1000 per call) in one response.
7. **In-process rate limits:** reset on restart and are not shared across
   processes.
8. **No caching infrastructure** was added because none is approved.
9. **Automated scans are evidence, not proof:** they do not prove absence of
   all defects.

## 10. Final module status

**M04 Soil Monitoring backend: VERIFIED PASS for implemented M04 scope.**

- M04 tests: 23 passed.
- Full regression: 126 passed (includes 4 shared security tests for proxy-header trust, CSP/HSTS and chunked body limits).
- Security scans: Bandit 0, pip-audit 0, Gitleaks 0 worktree/history.
- Database migration: `c4d9a7e1f2b3` (tested upgrade, downgrade, re-upgrade).
- No unresolved critical or high-severity M04 issue identified.
- No frontend code was changed, and no M05 or later module was started.
