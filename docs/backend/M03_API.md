# M03 – Dashboard API Documentation

| Field | Value |
|---|---|
| Document ID | M03-API |
| Title | M03 Main Dashboard API |
| Version | 1.0.0 |
| Status | Implemented and tested |
| Date | 2026-12-24 |
| Base path | `/api/v1/dashboard` |

## 1. Conventions

- Authentication: M01 bearer access token. Every route requires the
  `dashboard:view` permission. Missing or invalid token returns
  `401 {"error": "unauthorized"}`. Missing permission returns
  `403 {"error": "forbidden"}`.
- Read-only: all M03 routes use `GET`. There are no request bodies.
- Pagination: `limit` is 1–100 (default 20), `offset` is >= 0 (default 0).
  Invalid bounds return `422 validation_error`.
- Timestamps are UTC ISO 8601 strings. Every response includes `generated_at`.
- `null` means data is unavailable or not applicable. An empty list means the
  source exists and has no rows. No endpoint fabricates zero sensor readings.
- Rate limit: per authenticated user ID, `FT_DASHBOARD_RATE_LIMIT_PER_MINUTE`
  (default 120) requests per 60 seconds. Exceeding gives
  `429 {"error": "rate_limited"}` with `Retry-After`.
- Errors use the shared M01 generic body; no stack trace, SQL, secret or
  internal ID is returned.

## 2. Endpoint summary

| Method | Path | Purpose | Query parameters |
|---|---|---|---|
| GET | `/dashboard/summary` | Central summary counts and data source availability | — |
| GET | `/dashboard/farm-overview` | Own profile summary and farm registry availability | — |
| GET | `/dashboard/robot-overview` | Accessible robots with device and communication state | `limit`, `offset`, `status`, `operational_status`, `search` |
| GET | `/dashboard/device-overview` | Accessible devices with connectivity state | `limit`, `offset`, `status`, `device_type`, `online`, `search` |
| GET | `/dashboard/soil-overview` | Latest M04 soil readings per accessible device | — |
| GET | `/dashboard/environment-overview` | Latest M05 environmental readings per accessible device | — |
| GET | `/dashboard/irrigation-overview` | M08 irrigation integration status | — |
| GET | `/dashboard/water-overview` | M09 water integration status | — |
| GET | `/dashboard/power-overview` | M10 power integration status | — |
| GET | `/dashboard/location-overview` | M07 location integration status | — |
| GET | `/dashboard/alerts-overview` | M13/M17 alerts integration status | `limit`, `offset`, `severity`, `status` |
| GET | `/dashboard/recent-activities` | Scoped recent activity feed | `limit`, `offset`, `event_type`, `category` |

## 3. Dashboard summary

`GET /api/v1/dashboard/summary`

```json
{
  "generated_at": "2026-12-24T10:00:00Z",
  "scope": {
    "user_id": 3,
    "username": "vieweruser",
    "role": "viewer",
    "access_scope": "assigned_robots"
  },
  "counts": {
    "farms_total": null,
    "robots_total": 2,
    "robots_active": 2,
    "robots_inactive": 0,
    "robots_online": 1,
    "robots_offline": 1,
    "devices_total": 3,
    "devices_active": 3,
    "devices_inactive": 0,
    "devices_online": 1,
    "devices_offline": 2,
    "monitored_area_hectares": null,
    "active_alerts": null
  },
  "data_sources": [
    {"module": "M01", "name": "Authentication and user management", "status": "available", "reason": null, "last_updated": "..."},
    {"module": "M02", "name": "Robot and device management", "status": "available", "reason": null, "last_updated": "..."},
    {"module": "farm_registry", "name": "Farm and farmer registry", "status": "not_integrated", "reason": "...", "last_updated": null}
  ]
}
```

`access_scope` is `all` for administrator and `assigned_robots` for other
roles. Online robot count counts distinct active robots with at least one
active associated device whose heartbeat is within timeout. A robot with two
online devices is counted once.

## 4. Farm overview

`GET /api/v1/dashboard/farm-overview`

Returns the caller's own M01 profile (`farmer`: `user_id`, `username`,
`full_name`, `email`, `role`, `account_status`, `last_login_at`,
`registered_at`) and:

- `farm_registry`: module availability with status `not_integrated`
- `farms`: `[]` (empty until a farm registry exists)
- `total`: `null`
- `access_scope`: `all` or `assigned_robots`

The future farm item contract is documented in the schema (`farm_id`, `name`,
`utara_number`, `latitude`, `longitude`, `boundary_available`,
`area_hectares`, `registration_status`). No farm rows are produced now.

## 5. Robot overview

`GET /api/v1/dashboard/robot-overview`

Query: `limit`, `offset`, `status` (`active`/`inactive`),
`operational_status` (`idle`/`operating`/`maintenance`/`fault`), `search`
(name or robot UID, max 100 chars). Invalid enum values return 422.

Response fields:

- `generated_at`, `heartbeat_timeout_seconds`
- `farm_registry` (status `not_integrated`)
- `items`, `total`, `limit`, `offset`

Each item: `robot_uid`, `name`, `model`, `registration_status` (active or
inactive), `operational_status`, `online`, `connectivity_status`,
`associated_devices` (device ID, name, online, last seen, firmware),
`last_communication_at` (latest device last-seen time), `assigned_farm`
(`null`), `farm_assignment_status` (`not_integrated`), `updated_at`.

## 6. Device overview

`GET /api/v1/dashboard/device-overview`

Query: `limit`, `offset`, `status` (`active`/`inactive`), `device_type`
(`rover`/`simulator`), `online` (`true`/`false`), `search` (name or device ID,
max 100 chars).

Each item: `device_id`, `name`, `device_type`, `registration_status`,
`associated_robot` (`{robot_uid, name}` or `null`), `online`,
`connectivity_status`, `communication_health` (`online`, `stale`,
`no_heartbeat`, `disabled`), `last_heartbeat_at`, `firmware_version`.

Online rule matches M02: device must be active and have `last_seen_at` within
`FT_HEARTBEAT_TIMEOUT_SECONDS`. Inactive devices are never online. An
unassociated device is still visible to an administrator with
`associated_robot: null`; non-admins do not see unassociated devices.

## 7. Sensor and operational overview contracts

### 7.1 Soil overview (M04 integrated)

`GET /api/v1/dashboard/soil-overview` returns `integration` with
`module: "M04"` and `status: "available"`, plus one item per accessible
device (same scope rule as device overview: all devices for administrator,
active devices on assigned robots for other roles).

- `integration.last_updated`: newest accepted reading time in scope, or `null`.
- `latest_readings`: list of `SoilLatestReading` items.
- `total`: number of items in this response (no pagination on this route).

Each item:

- `device_id`
- `soil_moisture_percent`, `soil_ph`: calibrated value when a calibration
exists, otherwise the raw value; `null` when no reading exists.
- `soil_moisture_raw`, `soil_ph_raw`, `soil_moisture_calibrated`,
  `soil_ph_calibrated`, `calibration_date`
- `recorded_at`, `source` (`measured`/`simulated`), `sensor_available`
- `stale`, `freshness_status` (`fresh`, `stale`, `no_data`, `disabled`)

Freshness uses `FT_SOIL_STALE_TIMEOUT_SECONDS` (default 30). A device with
no accepted reading returns `no_data` and null values. An inactive device
returns `disabled`. No value is fabricated.

### 7.2 Environment overview (M05 integrated)

`GET /api/v1/dashboard/environment-overview` returns `integration` with
`module: "M05"` and `status: "available"`, plus one item per accessible
device (all devices for administrator, active devices on assigned robots for
other roles; same scope rule as device overview).

- `integration.last_updated`: newest accepted M05 reading `received_at` in
  scope, or `null` when no data exists.
- `latest_readings`: list of `EnvironmentLatestReading` items.
- `total`: number of items in this response (no pagination on this route).

Each item contains: `device_id`, `device_name`, `associated_robot_uid`,
`temperature_c` (°C), `humidity_percent` (%), `rain_status`
(`dry`/`rain`), `rainfall_mm` (always `null`; no approved amount sensor),
`recorded_at`, `received_at`, `source` (`measured`/`simulated`),
`schema_version`, `stale`, `freshness_status` (`fresh`, `stale`, `no_data`,
`disabled`) and `sensor_available`. Missing data is `null`, never invented.
Freshness uses `FT_ENVIRONMENT_STALE_TIMEOUT_SECONDS` (default 30).

`GET /api/v1/dashboard/summary` lists `M05` in `data_sources` with
`status: "available"` and the newest in-scope M05 `received_at` as
`last_updated`.

### 7.3 Overviews not integrated yet

The following return `integration` with `status: "not_integrated"` and the
owning module ID until that module exists:

| Path | Module | Available fields (currently null/empty) |
|---|---|---|
| `/irrigation-overview` | M08 | `irrigation_system_status`, `pump_status`, `recent_activities` (`[]`), `latest_activity_at` |
| `/water-overview` | M09 | `tank_level_percent`, `water_available_liters`, `flow_rate_liters_per_minute`, `consumption_summary`, `last_updated` |
| `/power-overview` | M10 | `battery_percentage`, `battery_voltage`, `solar_charging_status`, `power_system_health`, `last_updated` |
| `/location-overview` | M07 | `farm_latitude`, `farm_longitude`, `farm_boundary_available`, `robot_locations` (`[]`), `last_location_update`, `location_available: false` |
| `/alerts-overview` | M13 and M17 | `integrations` (two entries), `items` (`[]`), `total`, `active_alerts`, `critical_warnings`, `limit`, `offset` |

Alerts query: `severity` (`info`/`warning`/`critical`), `status`
(`active`/`acknowledged`/`cleared`), `limit`, `offset`. Invalid values return
422.

## 8. Recent activities

`GET /api/v1/dashboard/recent-activities`

Query: `limit`, `offset`, `event_type`, `category`
(`account`/`role`/`robot`/`device`/`association`/`credential`). Unknown event
type or category returns 422.

Included event types (whitelist):

- account: `account_created`, `account_updated`, `account_status_changed`,
  `account_deleted`
- role: `role_assigned`, `role_created`, `role_updated`,
  `role_permissions_updated`
- robot: `robot_registered`, `robot_updated`, `robot_status_changed`,
  `robot_operational_status_changed`, `robot_user_assigned`,
  `robot_user_removed`
- device: `device_registered`, `device_updated`, `device_status_changed`
- association: `device_associated`, `device_replaced`,
  `device_association_released`
- credential: `device_credential_rotated`, `device_credential_revoked`

Excluded from the feed: login/logout, token refresh, session, password reset,
MFA, device authentication failure and replay events. These remain in the
security audit table only.

Each item: `id`, `event_type`, `category`, `summary` (generated from a fixed
label plus safe robot/device references), `actor_user_id`, `actor_username`,
`target_user_id`, `robot_uid`, `device_id`, `occurred_at`. Raw audit metadata,
IP address, user agent, password, token and device secret are never returned.

Non-admin scope: event must have the caller as actor or target, or its
`robot_uid`/`device_id` metadata must match an accessible robot or an active
associated device. Sorting is newest first (`created_at` desc, then `id` desc).

## 9. OpenAPI

Mounted tag: `M03 Dashboard`. API version is `0.4.0` (M04 added).
