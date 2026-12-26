# M11 Technical Architecture

## Layers
Router (`app/modules/m11_digital_twin/router.py`) -> Schemas (`app/schemas/digital_twin.py`) -> Service (`app/services/digital_twin_service.py`) -> existing repositories/models. No M11 database writes.

## Data sources
- M07: farm boundary, zones, sensor positions, robot GPS locations.
- M02: robots, devices, heartbeats and device connection state.
- M06: active movement commands and emergency/obstacle stop control state.
- M04 / M05: latest soil and environment sensor readings.
- M03 / M11: M08, M09, M10, M12 and M17 are reported as `not_integrated`.

## State rules
- The twin mirrors server state with labels. It never computes a position on the client.
- Movement state comes from control state, then an open M06 command only while the device is online, then telemetry (`idle`, `stale`, `offline`, `unknown`).
- Freshness: per-reading freshness is kept; the sensor aggregate uses the worst state (`invalid`, `no_data`, `stale`) so stale values are not shown as fresh.
- A device positioned on another farm is excluded from a farm twin (admin cross-farm isolation).
- Missing readings are `null`, never zero.

## Real-time transport (interim)
- `app/services/digital_twin_transport.py` isolates transport status and event polling so M12 MQTT can replace it later.
- Consumes the shared in-process event store (`app/core/location_events.py`) through `recent_events_since`, filtered to the caller's accessible robots and owner-scoped events.
- Stream sends an initial `snapshot` event with cursor, then domain events with `id`; malformed event records are skipped; `sync` hints are sent every `FT_DIGITAL_TWIN_STREAM_REFRESH_SECONDS` without an `id` so the client cursor does not move; otherwise `: keepalive` comments.
- Sets `Cache-Control: no-store` and `X-Accel-Buffering: no`; exits on client disconnect.

## Configuration
- `FT_DIGITAL_TWIN_RATE_LIMIT_PER_MINUTE` (default 120)
- `FT_DIGITAL_TWIN_STREAM_REFRESH_SECONDS` (default 30, range 5..3600)

## Frontend
- `frontend/js/api.js`: `streamTwinFarm` uses `fetch()` with the bearer token in the Authorization header (never in the URL), supports `Last-Event-ID` resume, drops duplicate/out-of-order events, reconnects after 3 s, and stops on 403/404.
- `frontend/js/twin_app.js`: applies snapshots/events, skips full map/3D rebuilds when the rendered state signature is unchanged, resyncs after reconnect, and shows a fatal notice on inaccessible farms.
- `frontend/js/twin_map.js` and `frontend/js/twin_3d.js`: 2D map and canvas 3D views from server state only.
