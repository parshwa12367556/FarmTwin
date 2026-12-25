# M04 – Technical Architecture and Data Design

| Field | Value |
|---|---|
| Document ID | M04-ARCH |
| Title | M04 Soil Monitoring Technical Architecture and Integration Map |
| Version | 1.0.0 |
| Status | Implemented and tested |
| Date | 2026-12-24 |

## 1. Module structure

Module package: `backend/app/modules/m04_soil/` (one package per module ID,
NFR-MAINT-02).

| Layer | Files |
|---|---|
| API router and access dependencies | `app/modules/m04_soil/router.py` |
| Request/response schemas | `app/schemas/soil.py` (shared UTC type in `app/schemas/common.py`) |
| Service | `app/services/soil_service.py` |
| Repository | `app/repositories/soil_repo.py` |
| Models | `app/models/soil.py` |
| Migration | `migrations/versions/c4d9a7e1f2b3_m04_soil_monitoring.py` |
| Rate limiting | `app/core/rate_limit.py` (`soil_ingest_rate_limiter`, `soil_read_rate_limiter`) |
| Configuration | `app/core/config.py` (four `FT_SOIL_*` settings) |
| Audit events | `app/services/audit_service.py` (M04 event types added to the allowlist) |
| App mount | `app/main.py` (router under `/api/v1`, OpenAPI version `0.4.0`) |
| Dashboard integration | `app/services/dashboard_service.py` (`get_soil_overview`, summary M04 source), `app/schemas/dashboard.py` |
| Tests | `tests/api/test_m04_soil_api.py`, `tests/api/test_m04_soil_performance.py`, `tests/security/test_m04_soil_security.py`, `tests/database/test_m04_soil_data_integrity.py`, `tests/unit/test_m04_soil_unit.py` |

Rules followed: router calls service only; repository holds SQLAlchemy
queries; no raw SQL from input; no new dependency; new tables are isolated in
one migration.

## 2. Request flow

### 2.1 Telemetry ingest

1. Body size middleware applies `FT_SOIL_TELEMETRY_MAX_REQUEST_BODY_BYTES`
   (default 4096; 413 above the limit) to paths ending in `/soil-telemetry`.
2. FastAPI validates the body with `SoilTelemetryRequest` (extra fields
   forbidden; ranges; at least one value).
3. Service applies `enforce_device_auth_rate_limit(source_ip)` and
   `enforce_soil_ingest_rate_limit(device_id, source_ip)`.
4. Service authenticates the device with the M02 credential model:
   device lookup by public ID, active credential, SHA-256 secret verify with
   constant-time compare and a dummy hash for unknown devices. Failures record
   `device_auth_failed` and return `401 invalid_device_credentials`.
5. Service validates schema version, ranges, timestamp skew and source label
   against device type.
6. Latest calibration is loaded and applied (linear slope/offset, clamped to
   physical range). The reading is inserted with raw values, calibrated
   values and calibration reference.
7. Duplicate `(device_id, message_id)` is caught with `IntegrityError`,
   audited as `soil_telemetry_replayed`, and returns `409 replay_detected`.
8. On success: device `last_seen_at`, `last_ip` and credential `last_used_at`
   are updated in the same transaction; commit.

### 2.2 Reads

1. `soil_read_access` checks M01 permission `dashboard:view` and applies the
   per-user soil read rate limit (`soil_read_rate_limit_per_minute`).
2. History uses `soil_history_access`: permission `history:view` plus the
   same per-user read rate limit.
3. Query parameters are validated (`limit` 1–100, `offset` >= 0, `from`/`to`
   ISO 8601). Invalid timestamps or `from > to` return 422.
4. The service resolves device access with `device_service.ensure_device_access`
   (administrator: all; others: active device on an assigned robot). Missing or
   out-of-scope devices return the same `404 not_found`.

### 2.3 Writes (calibration and thresholds)

1. Route requires `settings:manage` permission.
2. Service calls `robot_service.require_admin_with_reauth(actor,
   current_password)` (administrator role plus current-password check; failure
   returns `403 reauthentication_failed`).
3. Values are validated (positive slopes; bounds minimum <= maximum).
4. Change is stored, audited, committed and returned.

## 3. Data model

| Table | Purpose | Key constraints |
|---|---|---|
| `soil_readings` | One accepted telemetry sample | Unique `(device_id, message_id)`; source check; at least one raw value; raw/calibrated range checks; FK device (cascade), FK calibration (`SET NULL`) |
| `soil_calibrations` | Calibration history per device (append-only rows) | Positive slope checks; FK device (cascade); FK user (`SET NULL`) |
| `soil_thresholds` | One threshold row per device | Unique `device_id`; range checks; min <= max checks; FK device (cascade); FK user (`SET NULL`) |
| `soil_crop_profiles` | Seven approved crop profiles and optional thresholds | Unique `crop_code`; range and min <= max checks; FK user (`SET NULL`) |

Indexes: `ix_soil_readings_device_recorded`,
`ix_soil_readings_device_received`, `ix_soil_readings_received`,
`ix_soil_calibrations_device_calibrated`, `ix_soil_crop_profiles_crop_code`,
plus `device_id` indexes from the models.

## 4. Query design

- Latest readings: one scoped device query (active association join for
  non-admins) plus one batched latest-reading query per page of devices using
  a grouped max(id) subquery. Calibration rows are loaded with the reading
  relationship. No per-device query loop.
- History: one count query and one page query on `(device_id, recorded_at)`
  index, ordered by `recorded_at DESC, id DESC`.
- Freshness is computed in the service from `received_at`, device status and
  `FT_SOIL_STALE_TIMEOUT_SECONDS`.
- M03 summary M04 data source uses `soil_repo.latest_received_at` with the
  same scope.

## 5. Module integration map

| Module | Integration | Status |
|---|---|---|
| M01 | Bearer auth, permission guard (`dashboard:view`, `history:view`, `settings:manage`), password re-authentication, audit table and error handlers | Integrated |
| M02 | Devices, device credentials, heartbeat clock-skew setting, active robot associations, user robot assignments, object access | Integrated |
| M03 | `/dashboard/soil-overview` returns latest readings with freshness and calibration; `/dashboard/summary` lists M04 as `available` with `last_updated` | Integrated |
| M05, M07, M08, M09, M10, M13, M17 | No endpoints or tables from those modules | Not started; M03 shows them as `not_integrated` |
| M12 | MQTT broker/ACL/TLS transport and WebSocket broadcast | Pending; M04 ingest is REST |

## 6. Configuration

| Setting | Env name | Default | Use |
|---|---|---|---|
| `soil_stale_timeout_seconds` | `FT_SOIL_STALE_TIMEOUT_SECONDS` | 30 | Fresh/stale boundary |
| `soil_ingest_rate_limit_per_minute` | `FT_SOIL_INGEST_RATE_LIMIT_PER_MINUTE` | 120 | Per device + IP ingest limit |
| `soil_rate_limit_per_minute` | `FT_SOIL_RATE_LIMIT_PER_MINUTE` | 120 | Per user read limit |
| `soil_telemetry_max_request_body_bytes` | `FT_SOIL_TELEMETRY_MAX_REQUEST_BODY_BYTES` | 4096 | Ingest body size limit |

Clock skew reuses the M02 setting `FT_HEARTBEAT_MAX_CLOCK_SKEW_SECONDS`
(default 300).

## 7. Performance and concurrency

- Query count is constant as rows grow (verified with 1 vs 26 devices and 10
  readings each, administrator and scoped viewer; ceiling 15 SELECTs).
- Pagination is bounded (1–100).
- Concurrent reads return identical results. Ingest uses one short write
  transaction; SQLite WAL and busy timeout come from the shared M01 database
  setup. Concurrent ingest with distinct message IDs stores all rows;
  concurrent duplicate message IDs stores one row and returns conflict to the
  other request.
- No caching layer is added.
