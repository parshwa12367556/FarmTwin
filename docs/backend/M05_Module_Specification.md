# M05 – Module Specification (Environmental Monitoring)

| Field | Value |
|---|---|
| Document ID | M05-SPEC |
| Title | M05 Environmental Monitoring Module Specification |
| Version | 1.0.0 |
| Status | Implemented and tested |
| Date | 2026-12-25 |
| Module | M05 Environmental Monitoring (backend only) |

## 1. Purpose

M05 accepts environmental telemetry from authenticated devices, stores it,
and serves current and historical air temperature, relative humidity and rain
status to the farmer dashboard. It also stores optional per-device
environmental thresholds for future alert processing.

M05 does not register devices (M02), create the dashboard (M03), or process
alerts, commands or irrigation actions (M06, M08, M13, M17).

## 2. Scope

| Area | Implemented behaviour |
|---|---|
| Environmental sensors | Readings are attached to existing M02 devices. No duplicate device registry exists. Devices may omit any measurement they do not support. |
| Telemetry ingest | Device-authenticated REST ingest with schema, range, unit, timestamp, source, size, rate, replay and device-state checks. |
| Latest readings | Authorized, scoped list of accessible devices with latest values, timestamps, age, stale flag, `freshness_status` and `sensor_available`. |
| History | Per-device readings with `from`/`to` time filters, descending chronological order, `limit`/`offset` pagination and bounded page size. |
| Thresholds | Optional per-device minimum/maximum temperature and humidity. Admin-only write with password re-authentication and audit. Configuration storage only; no alert engine. |
| M03 integration | `GET /api/v1/dashboard/environment-overview` reads real M05 data with M01/M02 scoping. `GET /api/v1/dashboard/summary` uses M05 as its environment data source. |

## 3. Approved Measurements and Validation

The approved hardware is the DHT22 air temperature/relative humidity sensor
and a rain state detector. No millimetre rainfall gauge is approved, and no
measurement type or unit outside this table is accepted.

| Measurement | Field | Unit | Accepted values | Notes |
|---|---|---|---|---|
| Air temperature | `temperature_c` | °C | -40.0 to 80.0 (DHT22 physical range) | Rejected outside range with audit event. |
| Relative humidity | `humidity_percent` | % | 0.0 to 100.0 | Rejected outside range with audit event. |
| Rain state | `rain_status` | status | `dry` or `rain` | State only, not a rainfall amount. |
| Rainfall amount | — | mm | Not accepted | `rainfall_mm` is not an input field. The M03 response field with this name is always `null` and reserved. |
| Rain event timing | — | — | Not implemented | FR-M05-03 (Should) is a documented limitation; no rain event table or endpoint exists. |

Rules:

- At least one of the three measurements is required per message.
- Missing measurements are stored as `NULL`; values are never invented.
- Extra or unknown fields (for example `rainfall_mm`, units, unknown
  measurement names) are rejected by the strict schema.
- NaN and infinite values are rejected by the schema.
- `schema_version` must be `"1"`.
- `source` must be `measured` or `simulated`. A `simulator` device must send
  `simulated`; a `rover` device must send `measured`.
- `msg_id` must match `^[A-Za-z0-9_.:-]{8,64}$` and is unique per device.
- `ts` must be a valid ISO 8601 timestamp within the configured clock skew
  (`FT_HEARTBEAT_MAX_CLOCK_SKEW_SECONDS`, M02 setting).
- Raw sensor values are stored unchanged. No unit conversion or rounding is
  applied.

## 4. Freshness and Availability States

Freshness uses the device's latest reading `received_at` and
`FT_ENVIRONMENT_STALE_TIMEOUT_SECONDS` (default 30 seconds).

| State | Meaning | `stale` | `sensor_available` |
|---|---|---|---|
| `fresh` | Active device has a reading received at or within the timeout. | `false` | `true` |
| `stale` | Active device has a reading older than the timeout. Values are still returned with the age. | `true` | `true` |
| `no_data` | Active device has no environmental reading. Values and timestamps are `null`. | `false` | `false` |
| `disabled` | Device is not active. Values from any previous reading are not reported as current; freshness says `disabled`. | `false` | `false` |

No reading is fabricated for missing, stale or disabled devices.

## 5. Threshold Configuration

Per device, up to four optional values are stored: `temperature_min_c`,
`temperature_max_c`, `humidity_min_percent`, `humidity_max_percent`.
Values must be inside the DHT22 ranges, and a minimum must not exceed its
maximum (checked by schemas, service and database constraints). Updates are
partial, administrator-only, require `current_password`, and are audited.

Thresholds are configuration data only. M05 has no evaluator, alert,
notification, command or irrigation trigger; those belong to M13 and other
modules.

## 6. Functional Requirements Mapping

| Requirement | Status | Implementation |
|---|---|---|
| FR-M05-01: capture approved environmental telemetry | Implemented | Device-authenticated ingest, strict schema, DHT22 ranges, rain state values. |
| FR-M05-02: provide latest and historical readings with freshness | Implemented | Latest list, freshness states, per-device history with time filters and pagination. |
| FR-M05-03: rain event start/end (Should) | Not implemented (documented limitation) | Rain status per reading only; no rain-event tracking or endpoint. |
| FR-M05-04: reject out-of-range readings and log rejection | Implemented | Service range checks raise 422 and write `environment_reading_rejected` audit events. |
| FR-M05-05: configurable thresholds for future alerts (configuration only) | Implemented as configuration storage | Per-device thresholds with admin re-authentication and audit; no alert engine. |

## 7. Out of Scope

- Device registration, heartbeat and credentials (M02).
- Alerts, notifications and threshold evaluation (M13, M17).
- Irrigation or command generation (M06, M08, M12).
- MQTT or other non-REST telemetry transport (M12).
- Rainfall millimetres and rain-event duration tracking (no approved sensor;
  FR-M05-03 Should).
- Crop-specific environmental profiles and retention/archival jobs.
- Frontend pages.

## 8. Known Limitations

1. **FR-M05-03 (Should):** rain-event start/end tracking is not implemented.
   Only the rain state at each reading is stored.
2. **No rainfall amount:** the approved rain sensor is a state detector, so
   `rainfall_mm` is not accepted and the M03 field stays `null`.
3. **Configuration thresholds only:** no alert or action uses the thresholds.
4. **No retention policy:** readings are kept until a future retention policy
   (M14/M16) is defined.
5. **REST ingest only:** MQTT authentication, ACL and topic isolation are
   pending M12.
6. **In-process rate limits:** limits reset on restart and are not shared
   across processes; the approved deployment uses one backend process.
7. **No DAST/penetration test:** automated tests and scans are evidence, not
   proof that no defect exists.
