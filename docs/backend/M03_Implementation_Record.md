# M03 – Implementation Record and Final Report

| Field | Value |
|---|---|
| Document ID | M03-REC |
| Title | M03 Main Dashboard Implementation Record and Final Report |
| Version | 1.0.0 |
| Status | Implemented and tested — VERIFIED PASS for M03 backend scope |
| Date | 2026-12-24 |
| Module | M03 Main Dashboard (backend only) |

## 1. Files inspected

M01/M02 code and documentation:

- `backend/app/main.py`, `app/core/{config,exceptions,rate_limit,cookies,security}.py`
- `backend/app/database/{base,session}.py`, `app/permissions/*`
- `backend/app/models/*` (users, roles, permissions, audit, robot, device)
- `backend/app/repositories/{audit,robot,device,user,role}_repo.py`
- `backend/app/services/{robot,device,heartbeat,audit,reauthentication,bootstrap}_service.py`
- `backend/app/modules/m01_auth/router.py`, `m02_devices/router.py`
- `backend/app/schemas/{common,auth,robot,device}.py`
- `backend/tests/conftest.py`, M01/M02 API, security, database and concurrency tests
- `backend/migrations/versions/*.py`, `backend/migrations/env.py`, `backend/README.md`
- `docs/backend/M01_*.md`, `docs/backend/M02_*.md` (records, API, security, data)

Requirements, architecture, database and security documents:

- `docs/02_Requirements/FT-DOC-07_Requirements_Specification.md`
- `docs/05_Backend_and_API/03_API_Standards.md`
- `docs/04_Database_Design/*`
- `docs/15_Security_and_Privacy/02_FARMTWIN_SECURITY_REQUIREMENTS.md`
- `docs/15_Security_and_Privacy/06_AUTHENTICATION_AND_AUTHORIZATION.md`
- `docs/00_Project_Management/07_Development_Phases.md`
- `docs/backend/BE001_Backend_Architecture_Review.md`
- `.env.example`, `requirements.txt`, `pytest.ini`, `.gitignore`

Git status was checked before and during work; existing M01/M02 code and
working changes were preserved.

## 2. Files created and modified

### Created

| Area | Files |
|---|---|
| API module | `backend/app/modules/m03_dashboard/__init__.py`, `router.py` |
| Schemas | `backend/app/schemas/dashboard.py` |
| Aggregation service | `backend/app/services/dashboard_service.py` |
| Repository | `backend/app/repositories/dashboard_repo.py` |
| Tests | `backend/tests/api/test_m03_dashboard_api.py`, `backend/tests/api/test_m03_dashboard_performance.py`, `backend/tests/security/test_m03_dashboard_security.py`, `backend/tests/database/test_m03_dashboard_data_integrity.py` |
| Documentation | `docs/backend/M03_Module_Specification.md`, `M03_Technical_Architecture.md`, `M03_API.md`, `M03_Database_Design.md`, `M03_Security_Controls.md`, `M03_Test_Results.md`, `M03_Implementation_Record.md` |
| Evidence | `docs/backend/evidence/bandit_m03_report.json`, `pip_audit_m03_report.json`, `gitleaks_m03_report.json`, `gitleaks_m03_history_report.json` |

### Modified

| File | Change |
|---|---|
| `backend/app/main.py` | Mount M03 router under `/api/v1`; OpenAPI version `0.4.0` (raised by M04); description updated |
| `backend/app/core/config.py` | Add `dashboard_rate_limit_per_minute` (`FT_DASHBOARD_RATE_LIMIT_PER_MINUTE`, default 120) |
| `backend/app/core/rate_limit.py` | Add `dashboard_rate_limiter` and `enforce_dashboard_rate_limit` |
| `backend/app/repositories/audit_repo.py` | Add `list_activity_events` with whitelist and object-scope filtering |
| `backend/tests/conftest.py` | Add M03 rate-limit test default and reset dashboard limiter |
| `.env.example` | Document `FT_DASHBOARD_RATE_LIMIT_PER_MINUTE=120` |
| `backend/README.md` | Reflect M01+M02+M03 implementation, endpoints, settings and docs |

No new Python package was added; `requirements.txt` was not changed. No
frontend file was changed. M01 and M02 business logic, models and endpoints
were not modified; only shared infrastructure hooks listed above were added.

## 3. API endpoints implemented

12 read-only endpoints under `/api/v1/dashboard`, all requiring M01 bearer
authentication and permission `dashboard:view`:

1. `GET /dashboard/summary`
2. `GET /dashboard/farm-overview`
3. `GET /dashboard/robot-overview`
4. `GET /dashboard/device-overview`
5. `GET /dashboard/soil-overview`
6. `GET /dashboard/environment-overview`
7. `GET /dashboard/irrigation-overview`
8. `GET /dashboard/water-overview`
9. `GET /dashboard/power-overview`
10. `GET /dashboard/location-overview`
11. `GET /dashboard/alerts-overview`
12. `GET /dashboard/recent-activities`

Pagination is supported on robot overview, device overview, alerts overview
and recent activities (limit 1–100, default 20). Filters are listed in
`M03_API.md`.

## 4. Database changes and migrations

**None.** No table, column, index, constraint or Alembic revision was added.
Alembic head after M05 is `d5e1b8f3a2c4` (M05 environmental monitoring,
which revises M04 `c4d9a7e1f2b3`; M04 revises `b8e4f1c2a9d7` from M02). M03
itself adds no migration and reads the existing M01/M02 tables plus M04 soil
and M05 environment tables with SQLAlchemy parameterized queries. No destructive migration or data deletion was run. M03 itself stores
no dashboard-specific data.

## 5. Module integration details

| Module | Integration |
|---|---|
| M01 | Authentication, `dashboard:view` permission guard, caller profile, actor username lookup for activities, existing rate-limit pattern and error handlers |
| M02 | Robots, devices, robot-user assignments, active associations, heartbeat last-seen state, firmware version, operational status, audit event source |
| Farm registry | No farm table/module exists in the completed baseline; response is `not_integrated` with own M01 profile only, empty farm list and `total: null` |
| M04 | Soil readings and calibrations for `/soil-overview`, `integration.status: available`, `last_updated` in summary data source (integrated 2026-12-25) |
| M05 | Environmental readings and freshness for `/environment-overview`, `integration.status: available`, `last_updated` in summary data source (integrated 2026-12-25) |
| M07, M08, M09, M10, M13, M17 | Explicit `not_integrated` integration descriptors with empty/null fields; no fabricated readings or alerts |
| M12 | No MQTT broker, ACL, TLS or WebSocket implementation in M03 |
| M06, M11, M14, M15, M16, M18..M22 | Not started; no endpoints or tables added |

## 6. Security controls implemented

- `dashboard:view` permission check on all 12 routes through M01 dependency;
  default deny.
- Role-based scope: administrator sees all accessible objects; non-admin sees
  only robots with active user assignment and devices actively associated
  with those robots.
- Farm overview returns only the caller's own profile.
- Activity feed object scoping via actor/target IDs and accessible
  robot/device references; whitelisted event types; safe summary text without
  raw metadata, IP, user agent, tokens, passwords or secrets.
- Query validation for pagination bounds, enums, max search lengths and
  unknown event type/category.
- Per-user sliding-window dashboard rate limit (429 with `Retry-After`).
- Parameterized SQLAlchemy queries only; no raw SQL string construction.
- UTC timestamps on every response.
- Shared M01 safe error handling and security headers; no stack traces, SQL
  or internal IDs exposed.
- No write route and no audit mutation; existing append-only audit table
  remains append-only.

Detailed mapping is in `M03_Security_Controls.md`. SEC-001..SEC-300 remains
blocked by BLK-01 and is not marked as verified.

## 7. Tests executed and results

| Suite | Result |
|---|---|
| M03 focused tests (4 files) | **20 passed, 0 failed** |
| Full backend regression (M01–M05) | **99 passed, 0 failed, exit 0** at M03 completion; **126 passed** after M04 integration; **148 passed** after M05 integration (2026-12-25) |
| M03 integration/permission/security tests | Passed (401, 403, scoping, secret checks, 429) |
| M03 data integrity tests | Passed (missing data, duplicates, large history, schema unchanged) |
| M03 performance tests | Passed (constant SELECT count as rows grew, pagination caps, 12 concurrent reads consistent) |

The only warning is the pre-existing Starlette/httpx deprecation warning. No
existing test was weakened or removed.

## 8. Security scan results

| Tool | Version | Result |
|---|---|---|
| Bandit | 1.9.4 | 0 issues (7121 LOC), exit 0 |
| pip-audit | 2.10.1 | 14 pinned requirements, 0 vulnerabilities, exit 0 |
| Gitleaks worktree | 8.30.1 | 0 findings (~2.98 MB), exit 0 |
| Gitleaks git history | 8.30.1 | 0 findings (~1.88 MB), exit 0 |

Evidence is in `docs/backend/evidence/*_m03*.json`.

## 9. Known limitations and pending dependencies

1. **BLK-01:** SEC-001..SEC-300 checklist definitions are unavailable; full
   control mapping is not done.
2. **No farm/farmer registry:** farm names, Utara/land record number, farm
   GPS/boundary, area and registration status are unavailable. M03 returns
   `not_integrated` and null/empty values instead of guesses.
3. **Sensor/operation modules pending:** soil (M04) and environment (M05) are
   integrated; location (M07), irrigation (M08), water (M09), power (M10),
   alerts (M13) and faults (M17) return `not_integrated`.
4. **WebSocket live updates** (FR-M03-04, SEC-333) are not implemented; M12
   and DEC-006 remain pending.
5. **Frontend layout** (FR-M03-03) is not part of this backend task.
6. **Robot online state** is derived from active associated device
   heartbeats because M02 has no robot heartbeat field.
7. **In-process rate limit:** resets on restart; not shared across processes.
8. **Activity metadata scoping** uses SQLite `json_extract` without a
   dedicated metadata index; very large audit tables may slow scoped queries.
9. **No caching infrastructure** was added because none is approved.
10. **Audit retention and heartbeat history pruning** remain as M01/M02
    limitations; M03 stores no data.

## 10. Final module status

**M03 Main Dashboard backend: VERIFIED PASS for implemented M03 scope.**

- M03 tests: 20 passed.
- Full regression: 148 passed after M05 integration (126 after M04, 99 at
  M03 completion).
- Security scans: Bandit 0, pip-audit 0, Gitleaks 0 worktree/history.
- Database migration: none in M03; current head `d5e1b8f3a2c4` (M05).
- No unresolved critical or high-severity M03 issue identified.
- M04 soil monitoring was added later and integrates into
  `/dashboard/soil-overview` and the `M04` summary data source.
- No frontend code was changed. No commit or push was performed as part of
  this update.

Stop point at M03 completion: do not begin M04. (M04 was started later by
separate task.)

## 11. Post-completion update: M04 soil integration (2026-12-25)

- `/dashboard/soil-overview` now returns M04 latest readings per accessible
device with raw and calibrated values, calibration date, source and
freshness. `integration.status` is `available` with `module: "M04"`.
- `GET /dashboard/summary` lists the `M04` data source as `available` with
`last_updated` from the newest accessible reading.
- Non-admin scope stays the same: active devices on assigned robots only.
- M04 tests: 23 passed (5 API, 3 performance, 5 security, 5 data integrity, 5 unit).
- Full regression after M04: 126 passed, 0 failed.
- M04 documentation set is in `docs/backend/M04_*.md` and the M04 scan
evidence is in `docs/backend/evidence/*_m04*.json`.

## 12. Post-completion update: M05 environment integration (2026-12-25)

- `/dashboard/environment-overview` now returns M05 latest readings per
  accessible device with temperature, humidity, rain status, timestamps,
  source, freshness (`fresh`/`stale`/`no_data`/`disabled`) and sensor
  availability. `integration.status` is `available` with `module: "M05"`.
  `rainfall_mm` remains `null` because the approved rain sensor reports state
  only.
- `GET /dashboard/summary` lists the `M05` data source as `available` with
  `last_updated` from the newest accessible environmental reading.
- Non-admin scope stays the same: devices on assigned robots only.
- M05 tests: 22 passed (5 API, 3 performance, 5 security, 5 data integrity,
  4 unit).
- Full regression after M05: 148 passed, 0 failed.
- M05 documentation set is in `docs/backend/M05_*.md` and the M05 scan
  evidence is in `docs/backend/evidence/*_m05*.json`.
