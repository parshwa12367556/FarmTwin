# M05 – Technical Architecture (Environmental Monitoring)

| Field | Value |
|---|---|
| Document ID | M05-ARCH |
| Title | M05 Environmental Monitoring Technical Architecture |
| Version | 1.0.0 |
| Status | Implemented and tested |
| Date | 2026-12-25 |

## 1. Module Structure

M05 keeps the FarmTwin layered architecture:

| Layer | File | Responsibility |
|---|---|---|
| Router | `backend/app/modules/m05_environment/router.py` | HTTP paths, headers, query bounds, permission dependencies, rate-limit hooks, ISO time parsing. |
| Schemas | `backend/app/schemas/environment.py` | Strict Pydantic request/response models, fixed units, extra fields forbidden, bounds and min/max checks. |
| Service | `backend/app/services/environment_service.py` | Device authentication, rate limits, field validation, rejection audit, replay handling, freshness, scoping, threshold updates. |
| Repository | `backend/app/repositories/environment_repo.py` | SQLAlchemy queries for readings, latest rows, device lists with access scope, threshold rows and latest timestamp. |
| Models | `backend/app/models/environment.py` | `EnvironmentReading` and `EnvironmentThreshold` tables, constraints and indexes. |
| Migration | `backend/migrations/versions/d5e1b8f3a2c4_m05_environment_monitoring.py` | Creates M05 tables; safe downgrade. |

Shared integration points:

- `backend/app/core/config.py` – four M05 settings.
- `backend/app/core/rate_limit.py` – M05 ingest and read limiters.
- `backend/app/services/audit_service.py` – M05 audit event types.
- `backend/app/main.py` – router mount, telemetry body-size limit, version
  `0.5.0`.
- `backend/app/services/dashboard_service.py` and
  `backend/app/schemas/dashboard.py` – M03 environment integration.
- `backend/app/models/__init__.py` – registers M05 models with SQLAlchemy.

## 2. Request Flow

### 2.1 Telemetry ingest

```text
POST /devices/{device_id}/environment-telemetry
  -> M05 router (headers X-Device-Id, X-Device-Secret; body limit middleware)
  -> EnvironmentTelemetryRequest (strict schema, finite numbers, at least one value)
  -> environment_service.process_environment_telemetry
       1. device-auth and environment-ingest rate limits (client IP from socket peer or trusted proxy)
       2. M02 device credential verification and active-state check
       3. schema version, value ranges, timestamp skew, source/device-type checks
          (failures write environment_reading_rejected and return 422)
       4. insert EnvironmentReading; unique (device_id, message_id)
          (duplicate writes environment_telemetry_replayed and returns 409)
       5. update device last_seen/last_ip and credential last_used, commit
  -> EnvironmentTelemetryResponse
```

No user bearer token can write telemetry. Authentication never reveals which
check failed; it returns `401 invalid_device_credentials`.

### 2.2 Latest readings

`GET /environment/latest` requires `dashboard:view`. The service resolves the
actor's accessible robot IDs (`robot_service.accessible_robot_ids`). The
repository then:

1. Lists accessible devices with one count query and one bounded page query
   (ordering by device ID, `limit <= 100`).
2. Fetches latest readings for exactly that page of device IDs (one query).
3. Maps rows to `EnvironmentLatestItem` with `age_seconds`, `stale`,
   `freshness_status` and `sensor_available`.

No per-device query loop exists, so query count is stable as the number of
devices or readings grows.

### 2.3 Device history

`GET /devices/{device_id}/environment/readings` requires `history:view` and
uses the shared M03 object check (`ensure_device_access`) so out-of-scope or
unknown devices return `404 not_found`. Queries filter by `recorded_at`
range ([from, to]), count the filtered rows and return the page ordered by
`recorded_at DESC, id DESC`. `limit` is 1..100 and `offset >= 0`.

### 2.4 Thresholds

`GET /devices/{device_id}/environment/thresholds` requires `dashboard:view`.
`PUT` requires `settings:manage`, administrator role through M01
`require_admin_with_reauth`, and the admin's `current_password`. The service
merges only supplied threshold fields, validates ranges and min/max, upserts
the single threshold row, writes `environment_device_thresholds_updated`
with changed field names only, and returns the row. Missing password is 422;
wrong password is 403 `reauthentication_failed`.

## 3. Data Model

- `environment_readings`: one row per accepted telemetry message. Stores raw
  `temperature_c`, `humidity_percent`, `rain_status`, `recorded_at` (device
  time, UTC) and `received_at` (server time, UTC). Unique
  `(device_id, message_id)`; check constraints for source, at-least-one value,
  DHT22 ranges and rain state; indexes for device+recorded, device+received
  and received.
- `environment_thresholds`: at most one row per device (`device_id` unique).
  Nullable thresholds with range and min<=max checks; `updated_by_user_id`
  references `users.id` with `ON DELETE SET NULL`.
- Foreign keys point to M02 `devices` with `ON DELETE CASCADE`.

See `M05_Database_Design.md` for columns and the migration.

## 4. M03 Integration

- `backend/app/services/dashboard_service.py`
  - `get_environment_overview` calls
    `environment_service.latest_environment_rows_for_scope`, which lists the
    actor-scoped devices and latest rows, then builds `EnvironmentLatestReading`
    items with real values, timestamps, `stale`, `freshness_status`,
    `sensor_available`, `recorded_at`, `received_at`, `source` and
    `schema_version`. `integration` is `M05` / `available` with
    `last_updated` equal to the latest `received_at` in scope, or `null` when
    no data exists. `total` is the number of devices in the scoped page.
  - `get_dashboard_summary` gets the latest `received_at` through
    `environment_repo.latest_received_at` with the same scope and marks `M05`
    as `available`.
- `EnvironmentLatestReading` keeps `rainfall_mm: float | None = None` for
  response compatibility; it is always `null` because the sensor has no
  rainfall amount measurement.
- No dashboard table or migration is added by M03 or M05 for this integration.

## 5. Configuration

| Setting | Default | Meaning |
|---|---|---|
| `FT_ENVIRONMENT_STALE_TIMEOUT_SECONDS` | 30 | Age above which a latest reading is `stale` (1..86400). |
| `FT_ENVIRONMENT_INGEST_RATE_LIMIT_PER_MINUTE` | 120 | Per device ID + client IP ingest limit per 60 seconds. |
| `FT_ENVIRONMENT_RATE_LIMIT_PER_MINUTE` | 120 | Per user read limit per 60 seconds. |
| `FT_ENVIRONMENT_TELEMETRY_MAX_REQUEST_BODY_BYTES` | 4096 | Maximum telemetry body size (Content-Length and chunked). |

M05 also uses existing M02 settings: `FT_HEARTBEAT_MAX_CLOCK_SKEW_SECONDS`,
`FT_DEVICE_AUTH_RATE_LIMIT_PER_MINUTE`, and the M01 trusted-proxy setting
`FT_TRUSTED_PROXY_IPS` for client IP resolution.

## 6. Performance and Concurrency

- Latest list and M03 environment overview use fixed query counts
  (permission/actor queries are shared with other routes; M05 latest adds the
  device count, device page and latest-reading batch).
- History and latest page sizes are capped at 100.
- Concurrent reads are consistent: each request uses its own session.
- Ingest uses a single transaction; a duplicate message raises an
  `IntegrityError`, the transaction is rolled back, a replay audit event is
  committed, and `409 replay_detected` is returned. The unique constraint
  guarantees one stored row under concurrent duplicate submissions.
- Rate limiting is in-process and per process (documented limitation).

## 7. Error Handling

Shared M01 handlers produce safe error bodies: no stack traces, SQL, secrets
or internal database IDs. M05-specific errors:

| HTTP | Error | Cause |
|---|---|---|
| 401 | `invalid_device_credentials` | Missing/wrong/inactive device credentials. |
| 409 | `replay_detected` | Duplicate `(device_id, message_id)`. |
| 422 | `validation_error` | Invalid schema, field, range, timestamp/skew, source rule or threshold. |
| 403 | `forbidden` / `reauthentication_failed` | Missing permission / admin role or wrong `current_password`. |
| 404 | `not_found` | Device does not exist or is outside the actor's scope. |
| 413 | `payload_too_large` | Telemetry body exceeds the M05 limit. |
| 429 | `rate_limited` | Ingest or read limit exceeded; includes `Retry-After`. |
