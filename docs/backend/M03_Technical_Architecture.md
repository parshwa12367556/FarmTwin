# M03 – Technical Architecture and Data Aggregation Design

| Field | Value |
|---|---|
| Document ID | M03-ARCH |
| Title | M03 Main Dashboard Technical Architecture, Aggregation Design and Module Integration Map |
| Version | 1.0.0 |
| Status | Implemented and tested |
| Date | 2026-12-24 |

## 1. Module structure

Module package: `backend/app/modules/m03_dashboard/` (one package per module
ID, NFR-MAINT-02).

| Layer | Files |
|---|---|
| API router and access dependency | `app/modules/m03_dashboard/router.py` |
| Response schemas | `app/schemas/dashboard.py` |
| Aggregation service | `app/services/dashboard_service.py` |
| Read-only aggregate repository | `app/repositories/dashboard_repo.py` |
| Audit activity query | `app/repositories/audit_repo.py` (`list_activity_events`) |
| Rate limiting | `app/core/rate_limit.py` (`dashboard_rate_limiter`, `enforce_dashboard_rate_limit`) |
| Configuration | `app/core/config.py` (`FT_DASHBOARD_RATE_LIMIT_PER_MINUTE`) |
| App mount | `app/main.py` (router under `/api/v1`, version `0.4.0`) |
| Tests | `tests/api/test_m03_dashboard_api.py`, `tests/api/test_m03_dashboard_performance.py`, `tests/security/test_m03_dashboard_security.py`, `tests/database/test_m03_dashboard_data_integrity.py` |

Rules followed: API calls service only; repository holds SQLAlchemy queries;
no raw SQL built from input; no writes or commits in M03; no new dependency;
no new table or migration.

## 2. Request flow

1. `dashboard_access` dependency runs `require_permission("dashboard:view")`
   from M01. It resolves the bearer token, active session, active user and
   active role, then loads the permission set from the database.
2. The dependency applies `enforce_dashboard_rate_limit(ctx.user.id)`.
3. FastAPI validates query bounds and enum values through `Query(...)`
   constraints.
4. The service validates domain filters, resolves the caller scope
   (`all` for administrator, assigned robot IDs otherwise), calls the
   repository and builds typed responses.
5. Global error handlers return generic error bodies.

## 3. Scope and authorization design

`robot_service.is_admin(actor)` and
`robot_service.accessible_robot_ids(db, actor)` are reused from M02:

- administrator: `allowed_robot_ids = None` (all robots and devices)
- non-administrator: active `robot_user_assignments` for the caller

Device scope for non-administrators is the set of devices with an active
(`released_at IS NULL`) association to an allowed robot. This matches the M02
object access rule. There are no path IDs on dashboard routes, so IDOR is
prevented by restricting every list, count and aggregate to the scope.
Search and filters are applied inside the scoped query, so they cannot widen
access.

Activity scope for non-administrators:

- `actor_user_id = caller` or `target_user_id = caller`, OR
- `json_extract(metadata_json, '$.robot_uid')` in accessible robot UIDs, OR
- `json_extract(metadata_json, '$.device_id')` in accessible active device
  IDs.

All values are bound parameters. Only a whitelist of event types is queried,
and the response is built from fixed labels plus validated reference IDs. Raw
metadata is never returned.

## 4. Data aggregation design

### 4.1 Summary

- `dashboard_repo.robot_counts`: one aggregate query for total/active/latest
  update, one distinct count query for online robots (active robot with an
  active associated device inside the heartbeat timeout).
- `dashboard_repo.device_counts`: one aggregate query for total, active,
  online (active device with `last_seen_at >= now - timeout`), latest
  heartbeat and latest update. For non-admins the query joins active
  associations and filters by allowed robot IDs.
- Online threshold is `now - FT_HEARTBEAT_TIMEOUT_SECONDS`. The rule is the
  same rule used by M02. A robot is online only when active and at least one
  active associated device is online.
- `robots_offline = robots_total - robots_online`,
  `devices_offline = devices_total - devices_online`.
- Farm total, monitored area and active alerts are `null`; their data sources
  are listed in `data_sources` with status `not_integrated`.

### 4.2 Robot overview

- Reuses `robot_repo.list_robots` with the allowed robot ID filter, so
  pagination, count, status/operational status/search filters and ordering
  are shared with M02.
- One additional query loads all active associated devices for the robots on
  the current page (`active_devices_by_robot`), grouped by robot ID in Python.
  No per-robot query loop is used.
- Per robot: device online state uses the M02 timeout rule; robot online is
  true only when the robot is active and any associated device is online;
  last communication time is the latest device `last_seen_at`.

### 4.3 Device overview

- `dashboard_repo.list_devices_for_overview`: one outer-join query returns
  devices with their robot UID/name from the active association, and one
  count query uses the same scope. For non-administrators the query joins the
  active association and filters by allowed robot IDs.
- Filters `status`, `device_type`, `online`, `search` are applied in SQL.
- Communication health is computed from status and last heartbeat:
  `disabled` (inactive), `online` (active and within timeout), `stale`
  (active with an old heartbeat) or `no_heartbeat` (active, never seen).

### 4.4 Activity feed

- `audit_repo.list_activity_events` runs one count query and one page query
  (audit event outer-joined to the actor user for username display), ordered
  by `created_at DESC, id DESC`.
- Event type and category filters are validated against the fixed allowlists.
- `summary` text is generated server-side from a fixed label map plus safe
  `robot_uid`/`device_id` references. Passwords, tokens, secrets, IP address,
  user agent and raw metadata are never exposed.

### 4.5 Soil overview (M04 integration)

`get_soil_overview` calls `soil_service.latest_soil_rows_for_scope` with the
same allowed-robot scope as device overview. The service runs one scoped
device query and one batch query for the latest reading per device; the
calibration row is loaded with the reading. No per-device query loop is used.

Each item shows the calibrated value in `soil_moisture_percent`/`soil_ph`
when a calibration exists, otherwise the raw value, and always shows raw and
calibrated values separately with `calibration_date`. Freshness uses the M04
timeout `FT_SOIL_STALE_TIMEOUT_SECONDS`: `fresh`, `stale`, `no_data` (no
accepted reading) or `disabled` (inactive device). `total` is the number of
returned device items. `integration` is `available` with `module: "M04"` and
`last_updated` equal to the newest reading `received_at` in scope.

### 4.6 Unavailable modules

The service does not read or write alert, GPS, power, water or irrigation
tables because none exist. Each integration endpoint returns a
static `ModuleAvailability` descriptor with status `not_integrated`, a clear
reason and empty/null data fields. Adding a module later means replacing the
descriptor and filling the documented contract fields; the dashboard does not
fail when an optional source is unavailable.

## 5. Module integration map

| Module | Owns | M03 use | Status |
|---|---|---|---|
| M01 Authentication and User Management | Users, roles, permissions, sessions, audit | `dashboard:view` guard, caller profile, actor usernames, activity source | Integrated |
| M02 Robot and Device Management | Robots, devices, assignments, associations, heartbeat, credentials, audit events | Summary counts, robot overview, device overview, activity source | Integrated |
| Farm / farmer registry | Farms, Utara/land record number, boundary, area, GPS | Farm overview list, summary farm count and area | Not implemented in baseline (`not_integrated`) |
| M04 Soil Monitoring | Soil moisture and pH readings | `/soil-overview`, summary `M04` data source freshness | Integrated |
| M05 Environmental Monitoring | Temperature, humidity, rain status | `/environment-overview`, summary `M05` data source freshness | Integrated |
| M06 Robot Movement and Control | Command state | Not in M03 brief; no command endpoint | Pending |
| M07 GPS Tracking and Mapping | Farm/robot coordinates and boundary | `/location-overview` | `not_integrated` |
| M08 Smart Irrigation | Pump and irrigation activity | `/irrigation-overview` | `not_integrated` |
| M09 Water Tank and Flow | Tank level, flow, consumption | `/water-overview` | `not_integrated` |
| M10 Battery and Solar | Battery, voltage, solar, health | `/power-overview` | `not_integrated` |
| M11 Digital Twin | 3D state | Not in M03 scope | Pending |
| M12 MQTT and Real-Time | Broker, ACL, TLS, WebSocket broadcast | Not implemented; M03 uses REST polling and heartbeat state | Pending |
| M13 Alerts and Notifications | Alert generation and history | `/alerts-overview`, summary active alerts | `not_integrated` |
| M14 History and Reporting | Telemetry history and charts | Not in M03 scope | Pending |
| M17 Fault and Safety | Faults, emergency stop, faults | `/alerts-overview` | `not_integrated` |

## 6. Performance design

- Aggregates use SQL `COUNT`, `SUM(CASE ...)`, `MAX` and `DISTINCT` instead of
  loading rows and counting in Python.
- Robot and device overviews use a page query and a count query; robot
  overview adds one batch query for associated devices. No N+1 query pattern
  exists as rows grow.
- Pagination is capped at 100 items for all lists.
- Existing indexes used: `ix_robots_status`, `ix_robots_operational_status`,
  `ix_devices_status`, `ix_devices_type`, `ix_devices_last_seen`,
  `ix_robot_device_assoc_robot`, `ix_robot_device_assoc_device`, the partial
  unique active-assignment/active-association indexes,
  `ix_auth_audit_event_type_created`, `ix_auth_audit_actor_created` and the
  `created_at` index on audit events.
- Reads use short SQLite read transactions; no M03 write lock exists, so
  concurrent dashboard reads do not block each other. WAL mode and busy
  timeout come from the shared M01 database setup.
- No caching layer is added (no caching infrastructure is approved yet).
- Activity scoping for non-admins uses `json_extract` on audit metadata, which
  has no dedicated index. This is documented as a known limitation for very
  large audit histories; the feed itself remains bounded by page size.

## 7. Configuration

M03 adds one setting:

- `FT_DASHBOARD_RATE_LIMIT_PER_MINUTE` – per-user dashboard request limit per
  60 seconds (default 120, range 1–10000).

Heartbeat timeout is reused from M02
(`FT_HEARTBEAT_TIMEOUT_SECONDS`, default 15).
