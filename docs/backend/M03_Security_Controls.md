# M03 – Security Controls and Authorization Mapping

| Field | Value |
|---|---|
| Document ID | M03-SEC |
| Title | M03 Main Dashboard Security Controls |
| Version | 1.0.0 |
| Status | Implemented and tested |
| Date | 2026-12-24 |

## 1. Baseline limitation (BLK-01)

The FarmTwin baseline definitions for SEC-001..SEC-300 are still unavailable
in the repository. As in M01 and M02, full mapping of SEC-001..SEC-300 is
**not done**, and no unverified control is marked VERIFIED PASS. This table
maps the requirements in `02_FARMTWIN_SECURITY_REQUIREMENTS.md`
SEC-301..SEC-363 that apply to M03.

## 2. Controls applicable to M03

| Control | Requirement | M03 implementation | Evidence / test | Status |
|---|---|---|---|---|
| SEC-303 | Backend role check on every protected route; default deny | All 12 dashboard routes use `dashboard_access` → `require_permission("dashboard:view")`; permission loaded from DB each request | `test_all_dashboard_routes_require_valid_token`, `test_dashboard_requires_dashboard_view_permission` | VERIFIED PASS |
| SEC-304 | Block privilege escalation | M03 adds no roles, permissions or write routes; M01 role management unchanged | `test_dashboard_requires_dashboard_view_permission` (permission changes only with admin re-auth) | VERIFIED PASS (read-only module) |
| SEC-314 | Secrets never in frontend, public files or logs | Dashboard responses never include device secret, hashes, configuration JSON, raw audit metadata, tokens or password data | `test_dashboard_responses_do_not_expose_secrets`, `test_activity_feed_is_scoped_and_does_not_leak_secrets` | VERIFIED PASS |
| SEC-325 | SQLAlchemy parameterized queries only | All dashboard repository and audit queries use SQLAlchemy expressions with bound parameters; no raw SQL string is built | Code inspection of `dashboard_repo.py`, `audit_repo.py` | VERIFIED PASS (code inspection) |
| SEC-326 | Validate every request: type, length, range, enum; 4xx with no state change | Query bounds (`limit` 1–100, `offset` >= 0), max lengths, enum validation in service; unknown filters rejected with 422; read-only routes make no state change | `test_device_overview_filters_and_pagination`, `test_unimplemented_overviews_are_explicit_and_never_fabricated`, `test_recent_activities_safe_summary_filters_and_pagination`, `test_pagination_caps_apply` | VERIFIED PASS |
| SEC-327 | Object access check; prevent IDOR | Non-admin counts, robot/device lists and activities are limited to assigned robots and actively associated devices; search/filters stay inside the scope; farm overview returns only own profile | `test_non_admin_sees_only_assigned_robots_and_devices`, `test_activity_feed_is_scoped_and_does_not_leak_secrets`, `test_large_activity_history_paginates_consistently_and_stays_scoped` | VERIFIED PASS |
| SEC-331 | Request size and rate limits | Shared M01 request-size middleware applies; M03 adds per-user sliding-window dashboard limit with `429` and `Retry-After` | `test_dashboard_rate_limit_per_user`; config default 120/min; `.env.example`; `conftest.py` reset | VERIFIED PASS (per-user dashboard routes; in-process limit) |
| SEC-332 | CORS restricted to dashboard origin | Shared M01 CORS middleware unchanged | Existing M01 config/tests | INHERITED FROM M01 |
| SEC-333 | WebSocket token/origin/permission/size checks | WebSocket live updates are not part of M03 implementation; belongs to M12 | Not applicable to M03 REST scope | NOT IMPLEMENTED (pending M12 / DEC-006) |
| SEC-334 | Safe errors without stack traces, paths, SQL, secrets or internal IDs | Uses shared global handlers in `main.py`; M03 raises `AppError`/validation errors only with safe codes | Existing M01/M02 handler tests; M03 422/429 tests check generic error body | VERIFIED PASS (shared handlers + M03 tests) |
| SEC-346 | Minimize account data | Farm overview returns only the caller's own stored profile; no email of other users | `test_non_admin_sees_only_assigned_robots_and_devices`, `test_farm_overview_returns_own_profile_and_unavailable_registry` | VERIFIED PASS |
| SEC-347 | GPS tracks and farm locations are sensitive | M07 is not integrated; location endpoint returns `location_available: false` and no coordinates; farm coordinates not exposed | `test_unimplemented_overviews_are_explicit_and_never_fabricated` | IMPLEMENTED — NOT VERIFIED (no GPS data exists yet) |
| SEC-350 | No third-party tracker/analytics in dashboard | M03 backend returns JSON only and adds no external resources | Code inspection | NOT APPLICABLE (frontend not changed) |
| SEC-351 | Log security events | M03 is read-only and adds no audit events; existing M01/M02 audit events remain append-only and are only read through the whitelisted activity feed | Code inspection; `test_recent_activities_safe_summary_filters_and_pagination` | VERIFIED PASS (read-only scope) |
| SEC-352 | Logs contain no passwords, tokens, secrets or full credentials | No secret values are logged or returned; activity summaries exclude sensitive payloads | `test_dashboard_responses_do_not_expose_secrets`, `test_activity_feed_is_scoped_and_does_not_leak_secrets` | VERIFIED PASS |
| SEC-354 | All events use UTC | All timestamps returned through `utcnow()` / `ensure_utc()`; generated_at and audit times are UTC | `test_dashboard_timestamps_are_iso_utc`; code inspection | VERIFIED PASS |
| SEC-355 | Secret scan with Gitleaks before phase exit | Gitleaks 8.30.1 worktree and git-history scans | `evidence/gitleaks_m03_report.json`, `evidence/gitleaks_m03_history_report.json` | VERIFIED PASS |
| SEC-356 | Pinned dependencies; Bandit and pip-audit before phase exit | No new dependency; Bandit 1.9.4 and pip-audit 2.10.1 clean | `evidence/bandit_m03_report.json`, `evidence/pip_audit_m03_report.json` | VERIFIED PASS |
| SEC-357 | Security regression tests for changed module | 20 M03 tests plus full backend regression 148 tests pass after M05 integration (soil-overview and environment-overview scope covered by M04/M05 security tests) | `M03_Test_Results.md` | VERIFIED PASS |
| SEC-358 | Backup before migrations; test restore | M03 adds no migration, so no new backup is required; existing M02/M01 backup-restore and migration tests still pass in the full regression | Existing `test_backup_restore.py` and migration tests; M03 schema test | VERIFIED PASS (no schema change) |
| SEC-361 | Transaction integrity and rollback | M03 has no write transaction; reads only | Code inspection; concurrency test | VERIFIED PASS (read-only) |
| SEC-363 | Retention/cleanup policy | No M03 data is stored; activity retention remains with M01 audit policy; heartbeat retention remains M02 limitation | Code inspection | NOT APPLICABLE TO M03 DATA |

## 3. Authorization matrix

| Route | administrator | operator / viewer with `dashboard:view` | No token | Without `dashboard:view` |
|---|---|---|---|---|
| All `/api/v1/dashboard/*` | 200, all accessible data | 200, assigned robots/devices only; own profile only | 401 | 403 |

M03 does not add write operations, so there is no re-authentication path and
no state-changing action.

## 4. Sensitive data filtering

- Device secret is returned only by M02 registration/rotation endpoints; M03
  never includes it.
- Robot/device overviews omit device configuration JSON, credential hashes
  and internal database IDs.
- Activity feed uses an event-type whitelist, a fixed label map, safe
  `robot_uid`/`device_id` reference validation (`^[A-Za-z0-9_.:-]{1,64}$`) and
  never returns raw `metadata_json`, IP address, user agent, password or token
  data.
- Farm overview returns only the authenticated caller's profile.

## 5. Residual risks and limits

1. **SEC-001..SEC-300 mapping blocked (BLK-01):** missing definitions. Not
   marked as verified.
2. **In-process rate limit:** resets on restart and is not shared across
   processes. The approved deployment is a single backend process.
3. **Activity metadata scope query is not indexed:** SQLite `json_extract`
   over `auth_audit_events.metadata_json` may scan for very large audit
   tables. Page size is capped at 100 and response fields are safe.
4. **No WebSocket authentication controls yet:** SEC-333 is M12/DEC-006 work.
5. **Farm/GPS privacy controls (SEC-347):** no farm or GPS data exists yet;
   integration contract is ready but verification waits for M07/farm registry.
6. **Automatic scanners are evidence, not proof:** Bandit, pip-audit and
   Gitleaks found no issues in this run, but they do not prove absence of all
   defects.
