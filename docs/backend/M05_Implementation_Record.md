# M05 – Implementation Record (Environmental Monitoring)

| Field | Value |
|---|---|
| Document ID | M05-REC |
| Title | M05 Environmental Monitoring Implementation Record |
| Version | 1.0.0 |
| Status | Complete (no commit or push) |
| Date | 2026-12-25 |

## 1. Files Inspected

- M01–M04 backend code, models, migrations, routers, services, repositories,
  schemas, tests and docs.
- M03 `dashboard_service.py`, `schemas/dashboard.py`, M03 API/security/
  database/performance tests.
- M04 soil implementation and docs as the pattern for layered structure,
  device-auth ingest, replay protection, freshness, thresholds, tests and
  security mapping.
- `requirements.txt`, `backend/README.md`, `.env.example`, `backend/README.md`,
  `scripts/security/build_control_register.py`, security register CSV and
  evidence directory.
- Git state: branch `main` at `674dda6` ("Module 3 - Phase 5"), with existing
  uncommitted M04/security work preserved. No destructive Git commands used;
  no commit or push performed.

## 2. Files Created and Modified

### Created

- `backend/app/models/environment.py`
- `backend/app/schemas/environment.py`
- `backend/app/repositories/environment_repo.py`
- `backend/app/services/environment_service.py`
- `backend/app/modules/m05_environment/__init__.py`
- `backend/app/modules/m05_environment/router.py`
- `backend/migrations/versions/d5e1b8f3a2c4_m05_environment_monitoring.py`
- `backend/tests/api/test_m05_environment_api.py`
- `backend/tests/api/test_m05_environment_performance.py`
- `backend/tests/security/test_m05_environment_security.py`
- `backend/tests/database/test_m05_environment_data_integrity.py`
- `backend/tests/unit/test_m05_environment_unit.py`
- `docs/backend/M05_Module_Specification.md`
- `docs/backend/M05_Technical_Architecture.md`
- `docs/backend/M05_API.md`
- `docs/backend/M05_Database_Design.md`
- `docs/backend/M05_Security_Controls.md`
- `docs/backend/M05_Test_Results.md`
- `docs/backend/M05_Implementation_Record.md`
- `docs/backend/evidence/bandit_m05_report.json`
- `docs/backend/evidence/pip_audit_m05_report.json`
- `docs/backend/evidence/gitleaks_m05_report.json`
- `docs/backend/evidence/gitleaks_m05_history_report.json`

### Modified

- `backend/app/core/config.py` – four M05 settings.
- `backend/app/core/rate_limit.py` – M05 ingest and read limiters/enforcement.
- `backend/app/services/audit_service.py` – M05 audit event types.
- `backend/app/models/__init__.py` – import/export M05 models.
- `backend/app/main.py` – mount M05 router, body-size limit path, version
  `0.5.0`, description.
- `backend/app/schemas/dashboard.py` – M03 environment reading schema
  (`freshness_status`, `stale`, nullable recorded time, reserved
  `rainfall_mm=None`).
- `backend/app/services/dashboard_service.py` – M03 environment overview and
  summary integration through M05 service/repository.
- `backend/tests/conftest.py` – M05 test env vars and limiter resets.
- `backend/tests/api/test_m03_dashboard_api.py` – environment-overview/
  summary expectations updated for live M05 integration.
- `backend/tests/database/test_m03_dashboard_data_integrity.py` –
  Alembic head and M05 tables checked.
- `backend/tests/database/test_m04_soil_data_integrity.py` – Alembic head
  updated to `d5e1b8f3a2c4`.
- `backend/tests/database/test_backup_restore.py` – restored database head
  check updated to `d5e1b8f3a2c4`.
- `.env.example` – M05 settings section.
- `backend/README.md` – M05 overview, settings, migration head and docs list.
- `docs/backend/M03_API.md`, `M03_Module_Specification.md`,
  `M03_Technical_Architecture.md`, `M03_Database_Design.md`,
  `M03_Test_Results.md`, `M03_Security_Controls.md`,
  `M03_Implementation_Record.md` – M05 environment integration, head and
  regression counts.
- `scripts/security/build_control_register.py` and
  `docs/15_Security_and_Privacy/03_SECURITY_CONTROL_REGISTER.csv` – M05
  tests/evidence mapped into the 300-control register.

## 3. API Endpoints Implemented

| Method | Path | Permission / auth |
|---|---|---|
| POST | `/api/v1/devices/{device_id}/environment-telemetry` | M02 device headers |
| GET | `/api/v1/environment/latest` | `dashboard:view` |
| GET | `/api/v1/devices/{device_id}/environment/readings` | `history:view`, device scope |
| GET | `/api/v1/devices/{device_id}/environment/thresholds` | `dashboard:view`, device scope |
| PUT | `/api/v1/devices/{device_id}/environment/thresholds` | `settings:manage`, admin, re-auth |

M03 contracts: `GET /api/v1/dashboard/environment-overview` and
`GET /api/v1/dashboard/summary` now use M05.

## 4. Database Changes and Migrations

- Revision `d5e1b8f3a2c4`, down revision `c4d9a7e1f2b3`.
- Creates `environment_readings` and `environment_thresholds` with
  constraints and indexes. No seed rows.
- Downgrade drops only the two M05 tables; upgrade/downgrade/re-upgrade
  verified in an isolated SQLite database.
- M01–M04 tables, permissions (19) and role permissions (30) unchanged.

## 5. Module Integration Details

- M01: bearer auth, permissions, admin re-authentication, audit service,
  rate-limiter framework, safe errors, trusted proxy IP handling.
- M02: device registration/credential verification, device state, heartbeat
  `last_seen_at` update, robot access scope, `ensure_device_access`.
- M03: environment overview uses M05 latest rows scoped to the actor;
  summary uses M05 latest received time; existing dashboard endpoints
  preserved (soil remains live from M04, others still `not_integrated`).
- M04: no code changes to M04 module; only its migration/head test updated
  for the new Alembic head.

## 6. Security Controls Implemented

- Device credentials only for ingest; bearer tokens rejected.
- Strict schema (extra fields forbidden, finite numbers), fixed units, DHT22
  ranges, rain state values, at-least-one value, schema version, source rules,
  timestamp skew.
- Replay protection through unique `(device_id, message_id)`; 409 and audit.
- Rejection audit events for invalid values/ranges/skew/source (FR-M05-04).
- Request body limit and per-device/IP ingest and per-user read rate limits.
- RBAC and object scope on all reads; admin + password re-auth for threshold
  writes; audit of changes.
- Shared security headers/proxy trust middleware from the security baseline.
- Safe errors and response filtering verified by security tests.
- Evidence refreshed: Bandit 0, pip-audit 0, Gitleaks worktree/history 0.

See `M05_Security_Controls.md` for the control mapping and residual risks.

## 7. Tests Executed and Results

- M05 focused: **22 passed, 0 failed** (API 5, security 5, database 5,
  performance 3, unit 4).
- M03 integration: covered by the M05 API/performance tests through the real
  M03 endpoints and updated M03 tests.
- M04 regression: included in full suite; 23 M04 tests unchanged in count.
- Full M01–M05 regression: **148 passed, 0 failed, 0 skipped, 0 errors,
  1 warning** (pre-existing Starlette/httpx deprecation warning).
- Previous baseline 126 passed; total now 148.

## 8. Security Scan Results

| Scan | Result | Evidence |
|---|---|---|
| Bandit 1.9.4 | 0 issues (10013 LOC, 0 nosec) | `evidence/bandit_m05_report.json` |
| pip-audit 2.10.1 | 38 resolved dependencies, 0 vulnerabilities | `evidence/pip_audit_m05_report.json` |
| Gitleaks worktree | 0 findings (~4.36 MB) | `evidence/gitleaks_m05_report.json` |
| Gitleaks history | 0 findings (~2.48 MB, 20 commits) | `evidence/gitleaks_m05_history_report.json` |

No findings were suppressed and no dependency was added.

## 9. Known Limitations and Pending Dependencies

1. **FR-M05-03 (Should):** rain-event start/end tracking is not implemented.
   Only per-reading rain state (`dry`/`rain`) exists.
2. **No rainfall amount:** the approved rain sensor is a state detector;
   `rainfall_mm` is not accepted as input and is always `null` in M03.
3. **Thresholds are configuration only:** no alert engine or action (M13,
   M17, M06, M08) evaluates them.
4. **REST ingest only:** MQTT authentication/ACL/TLS/topic isolation pending
   M12.
5. **No retention policy:** readings are kept indefinitely until M14/M16.
6. **In-process rate limits:** reset on restart; single-process deployment.
7. **No DAST or production deployment gate:** automated scans/tests only.
8. **Manual backup before real migration:** the M01 procedure is required
   before upgrading a production-like database.

## 10. Final Module Status

M05 Environmental Monitoring is implemented with source code, migration,
M03 integration, automated tests (unit, API, security, database,
performance), security scans and documentation. Acceptance status:
**VERIFIED PASS** for the implemented scope, with the limitations above.
No M06 work was started. No commit or push was performed.
