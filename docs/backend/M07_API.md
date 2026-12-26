# M07 API

## Farm boundary
- POST /api/v1/farms/boundary
- GET /api/v1/farms/boundary
- GET /api/v1/farms/boundary/revisions
- POST /api/v1/farms/boundary/verify

## Zones
- POST /api/v1/farms/zones
- GET /api/v1/farms/zones
- PATCH /api/v1/farms/zones/{zone_id}
- DELETE /api/v1/farms/zones/{zone_id}

## Robot GPS
- POST /api/v1/devices/{device_id}/location (device auth via X-Device-Id, X-Device-Secret; body limit `FT_LOCATION_TELEMETRY_MAX_REQUEST_BODY_BYTES`)
- GET /api/v1/robots/{robot_uid}/location (`dashboard:view`)
- GET /api/v1/robots/{robot_uid}/locations (`history:view`; supports `limit`, `offset`, `since`, `until`)

## Sensor positions
- PUT /api/v1/devices/{device_id}/position
- GET /api/v1/farms/positions

## Map
- GET /api/v1/farms/map
- GET /api/v1/farms/location/stream (SSE, interim transport)

## M03
- GET /api/v1/dashboard/location-overview
