# M07 Technical Architecture

## Event contracts (interim)
- `location.updated`: published on GPS ingestion to the in-process event store (`app/core/location_events.py`) tagged with internal `_robot_id`.
- Consumed via SSE `GET /api/v1/farms/location/stream`, which filters events strictly to the caller's accessible robots and advances its cursor via `recent_events_since` so no events are dropped between polling intervals.
- Emits `: keepalive` comments when idle, sets `X-Accel-Buffering: no`, and exits cleanly on client disconnect.
- M12 MQTT integration pending.

## Area calculation
Equirectangular projection using `cos(mean latitude)`. Server-calculated only.

## Polygon validation
Min 4 points, max 2000, lat `-90..90`, lon `-180..180`, no consecutive or non-consecutive duplicate vertices (single explicit closing vertex supported), no self-intersection or collinear segment overlap, area > 0.

## Configuration
- `FT_LOCATION_STALE_TIMEOUT_SECONDS` (default 300)
- `FT_LOCATION_INGEST_RATE_LIMIT_PER_MINUTE` (default 120)
- `FT_LOCATION_RATE_LIMIT_PER_MINUTE` (default 120)
- `FT_LOCATION_TELEMETRY_MAX_REQUEST_BODY_BYTES` (default 4096)

## Data flow
Router -> Schema -> Service -> Repository -> DB. Reuses M01/M02/M03/M06. Batch device lookups via `device_repo.get_devices_by_ids` avoid N+1 queries on list/map endpoints.
