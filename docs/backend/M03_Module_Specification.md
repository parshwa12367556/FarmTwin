# M03 – Main Dashboard Module Specification

| Field | Value |
|---|---|
| Document ID | M03-SPEC |
| Title | M03 Main Dashboard Module Specification |
| Version | 1.0.0 |
| Status | Implemented and tested (M01 and M02 VERIFIED PASS baseline) |
| Date | 2026-12-24 |
| Owner | Individual Developer (Project Owner) |
| Base path | `/api/v1/dashboard` |

## 1. Objective

M03 provides a secure, read-only Main Dashboard backend for FarmTwin. It
aggregates information from completed modules (M01 Authentication and User
Management, M02 Robot and Device Management) into overview APIs for the
dashboard frontend. It reuses M01 authentication, roles, permissions and audit
data, and M02 robots, devices, robot-user assignments, associations and
heartbeat state.

M03 does not own domain tables, does not write domain state, does not create
alerts or sensor readings, and does not start M04 or later modules.

## 2. Scope

In scope:

- Main dashboard summary counts and data source availability.
- Note (2026-12-25): M04 soil monitoring was implemented separately and
  replaces the soil `not_integrated` contract with live latest readings
  (section 4, row E, and `M03_API.md` section 7.1).
- Note (2026-12-25): M05 environmental monitoring was implemented separately
  and replaces the environment `not_integrated` contract with live latest
  readings, freshness and sensor availability (section 4, row F, and
  `M03_API.md` section 7.1).
- Current user profile summary and farm overview contract.
- Robot overview with assigned farm placeholder, operational status,
  associated devices and last communication time.
- Device overview with associated robot, online/offline state from accepted
  heartbeat data, last heartbeat time, firmware version and communication
  health.
- Integration contracts for soil, environment, irrigation, water, power,
  location and alerts with explicit `not_integrated` status where the owning
  module does not exist yet.
- Recent activity feed built from the append-only M01/M02 audit log with
  object-scoped visibility and safe summaries.
- Pagination, filters, validation, per-user rate limiting, authorization and
  tests.

Out of scope (not implemented in M03):

- M04 soil monitoring, M05 environmental monitoring, M06 movement commands,
  M07 GPS/mapping, M08 irrigation, M09 water, M10 battery/solar, M11 Digital
  Twin, M12 MQTT broker/WebSocket live updates, M13 alerts, M14 history
  charts, M15 reports, M16 settings, M17 faults, M18 simulator, M19..M22 AI.
- Farm and farmer registration. No farm registry exists in the completed
  M01/M02 baseline, so farm data is reported as unavailable.
- Frontend code, database schema changes, new roles or new permissions.
- Caching infrastructure, MQTT broker features, GPS algorithms and irrigation
  control.

## 3. Actors and permissions

M03 adds no roles and no permissions. Every dashboard route requires the
existing M01 permission `dashboard:view` (granted to administrator, operator
and viewer by default).

| Actor | Data scope |
|---|---|
| administrator | All robots, devices and audit activities |
| operator / viewer (or any non-administrator with `dashboard:view`) | Only robots with an active assignment to that user, and only devices with an active association to those robots. Activity feed is limited to events where the user is actor or target, or where metadata references an accessible robot/device. |

Farm overview always returns only the caller's own M01 profile. A non-admin
who has no assigned robots sees zero robots/devices and has no robot/device
activities.

## 4. Functional requirements mapping

This brief extends the approved FT-DOC-07 FR-M03 items for the backend scope.
FR-M03-03 (responsive frontend layout) and FR-M03-04 (WebSocket live update)
are frontend/M12 work and are not part of this backend module.

| Brief area | Implemented behaviour |
|---|---|
| A. Main Dashboard Summary | `GET /summary`: accessible robot/device totals, active/inactive, online/offline, unavailable farm/area/alert values as `null`, data source freshness list. |
| B. Farmer and Farm Overview | `GET /farm-overview`: own profile summary, empty farms list, `total: null`, `farm_registry: not_integrated`. No farm data is invented. |
| C. Robot Overview | `GET /robot-overview`: identifier, name, model, registration status, operational status, associated devices, derived online state, last communication time, assigned farm placeholder. |
| D. Device Connectivity Overview | `GET /device-overview`: identifier, associated robot, online state from heartbeat timeout, last heartbeat time, firmware version, registration status, communication health (`online`, `stale`, `no_heartbeat`, `disabled`). Never marks a device online without a recent accepted heartbeat. |
| E. Soil Monitoring Summary | `GET /soil-overview`: M04 status `available`; latest reading per accessible device with raw and calibrated values, calibration date, source and freshness (`fresh`/`stale`/`no_data`/`disabled`). Missing data is `null`, never invented. |
| F. Environmental Monitoring Summary | `GET /environment-overview`: M05 status `available`; latest temperature, humidity, rain state, timestamps, source, freshness (`fresh`/`stale`/`no_data`/`disabled`) and sensor availability per accessible device. Missing data is `null`, never invented. `rainfall_mm` is always `null` (no approved amount sensor). |
| G. Irrigation Overview | `GET /irrigation-overview`: M08 status `not_integrated`, null status fields, empty activity list. |
| H. Water Tank and Flow Overview | `GET /water-overview`: M09 status `not_integrated`, null level/flow/consumption. |
| I. Battery and Solar Overview | `GET /power-overview`: M10 status `not_integrated`, null battery/solar/health fields. |
| J. GPS and Farm Location Overview | `GET /location-overview`: M07 status `not_integrated`, null farm coordinates, empty robot locations, `location_available: false`. |
| K. Alerts and Notifications Summary | `GET /alerts-overview`: M13 and M17 status `not_integrated`, empty alert list, `total/active_alerts/critical_warnings: null`; supports severity/status filters and pagination contract. |
| L. Recent Activities | `GET /recent-activities`: whitelisted M01/M02 activity events, safe summary text, object-scoped for non-admins, paginated, filterable by event type or category. |

## 5. Status terms used in responses

| Term | Meaning |
|---|---|
| `available` | Data source is implemented (M01, M02, M04). |
| `not_integrated` | Owning module is not implemented yet. Values are `null` or empty lists, never guessed defaults. |
| `online` | Device is active and `last_seen_at` is within `FT_HEARTBEAT_TIMEOUT_SECONDS`. Robot online means an active robot has an active associated device that is online. |
| `stale` | Device has an old heartbeat beyond the timeout. |
| `no_heartbeat` | Active device has never sent an accepted heartbeat. |
| `disabled` | Device status is inactive. |

## 6. Known scope limits

- No farm/farmer registry exists in M01/M02. Farm names, Utara/land record
  number, farm GPS, boundary, area and registration status cannot be returned.
- Soil data is available from M04 and environmental data is available from
  M05. Irrigation, water, power, location, alert and fault data are
  unavailable until M07, M08, M09, M10, M13 and M17 exist.
- Live WebSocket updates belong to M12.
- M03 does not write audit events because every route is read-only.
- SEC-001..SEC-300 mapping remains blocked by BLK-01.
