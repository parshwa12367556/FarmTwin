# M03 – Test Results and Performance Findings

| Field | Value |
|---|---|
| Document ID | M03-TEST |
| Title | M03 Main Dashboard Test Results and Performance Findings |
| Version | 1.0.0 |
| Status | Executed and passed |
| Date | 2026-12-24 |
| Test environment | Windows, Git Bash, Python 3.12.10, pytest 9.0.3, isolated temporary SQLite files |

## 1. Commands run

```bash
cd backend
python -m pytest tests/api/test_m03_dashboard_api.py \
  tests/security/test_m03_dashboard_security.py \
  tests/database/test_m03_dashboard_data_integrity.py \
  tests/api/test_m03_dashboard_performance.py --tb=short -q

python -m pytest --tb=short -q
```

## 2. M03 test result

**20 passed, 0 failed** (one pre-existing Starlette/httpx deprecation
warning).

| File | Tests | Coverage |
|---|---|---|
| `tests/api/test_m03_dashboard_api.py` | 7 | Empty summary, M01/M02 summary counts, robot/device overview, stale heartbeat offline transition, filters and pagination, farm overview profile, unavailable integration contracts, safe activity feed, UTC timestamps |
| `tests/security/test_m03_dashboard_security.py` | 6 | 401 without token on all 12 routes, `dashboard:view` permission enforcement, cross-user isolation, activity scoping and secret leakage, response secret scan, per-user rate limit |
| `tests/database/test_m03_dashboard_data_integrity.py` | 4 | No new tables/migration head unchanged, missing heartbeat and disabled states, duplicate device per robot not double-counted, large activity history pagination and scoping |
| `tests/api/test_m03_dashboard_performance.py` | 3 | Constant query count as rows grow, pagination caps, concurrent dashboard reads |

## 3. Full backend regression

Latest run after M05 integration (2026-12-25): **148 passed, 0 failed, exit
code 0** (M01 + M02 + M03 + M04 + M05). The only warning is the existing
Starlette/httpx deprecation warning; no existing test was excluded. M03
baseline was 79 passed (M01+M02); M03 adds 20 tests, M04 adds 23 tests, M05
adds 22 tests and 4 shared security tests cover proxy-header trust, CSP/HSTS
and chunked body limits. M03 environment-overview and summary tests now
expect `M05` status `available`, and the M03/M04 migration tests expect head
`d5e1b8f3a2c4`.

M03 soil-overview integration is tested in:

- `tests/api/test_m04_soil_api.py::test_latest_calibration_and_stale_marking`
  (real M04 readings, calibration, freshness, scoping and summary source),
- `tests/api/test_m03_dashboard_api.py::test_unimplemented_overviews_are_explicit_and_never_fabricated`
  (M04 status `available` with an empty dataset).

## 4. Functional coverage matrix

| Requirement area | Result | Test(s) |
|---|---|---|
| Dashboard summary | Pass | `test_empty_dashboard_reports_zero_and_unavailable_sources`, `test_summary_robot_and_device_overview_from_m02`, `test_duplicate_devices_per_robot_do_not_double_count` |
| Farm overview with ownership restriction | Pass | `test_farm_overview_returns_own_profile_and_unavailable_registry`, `test_non_admin_sees_only_assigned_robots_and_devices` |
| Robot overview integration with M02 | Pass | `test_summary_robot_and_device_overview_from_m02`, `test_device_overview_filters_and_pagination` |
| Device overview / no false online | Pass | `test_summary_robot_and_device_overview_from_m02`, `test_missing_data_and_offline_states_are_reported_honestly` |
| Sensor / operational contracts | Pass | `test_unimplemented_overviews_are_explicit_and_never_fabricated`; soil-overview data in `tests/api/test_m04_soil_api.py::test_latest_calibration_and_stale_marking` |
| Alerts overview | Pass | `test_unimplemented_overviews_are_explicit_and_never_fabricated` |
| Recent activities | Pass | `test_recent_activities_safe_summary_filters_and_pagination`, `test_activity_feed_is_scoped_and_does_not_leak_secrets` |
| Farmer isolation / no cross-farmer leakage | Pass | `test_non_admin_sees_only_assigned_robots_and_devices`, `test_activity_feed_is_scoped_and_does_not_leak_secrets` |
| Role/permission restrictions | Pass | `test_dashboard_requires_dashboard_view_permission`, `test_all_dashboard_routes_require_valid_token` |
| Missing sensor/GPS data, unavailable modules | Pass | `test_unimplemented_overviews_are_explicit_and_never_fabricated`, `test_missing_data_and_offline_states_are_reported_honestly` |
| Empty dashboard | Pass | `test_empty_dashboard_reports_zero_and_unavailable_sources` |
| Missing heartbeat / offline devices | Pass | `test_summary_robot_and_device_overview_from_m02`, `test_missing_data_and_offline_states_are_reported_honestly` |
| Duplicate records (two devices on one robot) | Pass | `test_duplicate_devices_per_robot_do_not_double_count` |
| Large activity histories | Pass | `test_large_activity_history_paginates_consistently_and_stays_scoped` |
| Pagination limits | Pass | `test_pagination_caps_apply`, `test_device_overview_filters_and_pagination` |
| Query efficiency / no N+1 growth | Pass | `test_overview_query_count_does_not_grow_with_rows` |
| Concurrent dashboard requests | Pass | `test_concurrent_dashboard_reads_are_consistent` |

## 5. Performance findings

- **Query count is constant as data grows.** With SQLAlchemy statement
  counting, each tested operation (`summary`, `robot-overview`,
  `device-overview`, `recent-activities`) executed the same number of SELECT
  statements with 1 robot/device as with 26 robots/devices, for both an
  administrator and a scoped viewer. The measured ceiling in the test is 15
  SELECT statements per request (viewer robot overview is the highest at 11;
  the rest are lower). No per-row query pattern was found.
- **Aggregation correctness:** a robot with two online devices counts as one
  online robot; an inactive robot is not online even if its former device
  still has a recent heartbeat; devices are counted once because a device can
  have at most one active association.
- **Pagination bounded:** limit is validated at 1..100 for robot, device,
  activity and alert lists; offset is non-negative. Large activity history
  (200+ rows) returned disjoint, correctly ordered pages with the same total.
- **Concurrency:** 12 concurrent dashboard service calls (summary, device
  overview, activity feed) on 6 worker threads returned identical, consistent
  results. M03 performs reads only, so it holds no write lock.
- **Known performance limit:** non-admin activity scoping uses SQLite
  `json_extract` over audit metadata without a dedicated index. The activity
  page itself is capped at 100; a very large audit table may make the scoped
  count/filter slower. No caching infrastructure was added because none is
  approved.

## 6. Security scans and static checks

| Tool | Version | Command / scope | Result | Evidence |
|---|---|---|---|---|
| Bandit | 1.9.4 | `python -m bandit -r app -f json -o ../docs/backend/evidence/bandit_m03_report.json` | 0 issues (7121 LOC scanned), exit 0 | `evidence/bandit_m03_report.json` |
| pip-audit | 2.10.1 | `python -m pip_audit -r ../requirements.txt --disable-pip --no-deps --timeout 5 --progress-spinner off -f json -o ../docs/backend/evidence/pip_audit_m03_report.json` | 14 pinned requirements, 0 known vulnerabilities, exit 0 | `evidence/pip_audit_m03_report.json` |
| Gitleaks (worktree) | 8.30.1 | `./.tools/gitleaks.exe dir . --config docs/backend/evidence/gitleaks.toml --report-format json --report-path docs/backend/evidence/gitleaks_m03_report.json --no-banner` | 0 findings (~2.98 MB scanned), exit 0 | `evidence/gitleaks_m03_report.json` |
| Gitleaks (git history) | 8.30.1 | `./.tools/gitleaks.exe git . --config docs/backend/evidence/gitleaks.toml --report-format json --report-path docs/backend/evidence/gitleaks_m03_history_report.json --no-banner` | 0 findings (~1.88 MB scanned), exit 0 | `evidence/gitleaks_m03_history_report.json` |

No new Python dependency was added; `requirements.txt` is unchanged from the
M02/M01 verified pin set. The Gitleaks config and evidence folder were not
changed except for adding M03 report files.

## 7. Final assessment

**M03 status: VERIFIED PASS for the implemented backend scope.**

No unresolved critical or high-severity M03 security issue was identified.
Automatic scans are evidence, not proof of absence of all defects. Blocked or
pending items:

- BLK-01: SEC-001..SEC-300 checklist definitions unavailable; full mapping
  not done.
- Farm/farmer registry is not part of the completed baseline, so farm data
  returns `not_integrated` and `null`/empty values.
- M07, M08, M09, M10, M13, M17 data sources return
  `not_integrated`. Soil data is available from M04 and environmental data
  from M05 (`available`).
- WebSocket live updates (FR-M03-04, SEC-333) belong to M12/DEC-006.
- Frontend dashboard pages (FR-M03-03) are not part of this backend task.
