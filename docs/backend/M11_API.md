# M11 API

All endpoints are read-only under `/api/v1` with prefix `/digital-twin`. They require M01 authentication and `dashboard:view` (`history:view` on history) plus the M11 per-user read rate limit.

## Endpoints
- GET /api/v1/digital-twin/farms — accessible farms list
- GET /api/v1/digital-twin/farms/{farm_id} — farm twin metadata and boundary
- GET /api/v1/digital-twin/farms/{farm_id}/state — full farm twin state (farms, zones, robots, sensors, equipment, module statuses, transport)
- GET /api/v1/digital-twin/robots/{robot_uid} — single robot twin state
- GET /api/v1/digital-twin/farms/{farm_id}/sensors — sensor list (`positioned_only`, `sensor_type`, `limit`, `offset`)
- GET /api/v1/digital-twin/farms/{farm_id}/history — GPS history (`robot_uid`, `since`, `until`, `limit`, `offset`)
- GET /api/v1/digital-twin/farms/{farm_id}/stream — interim SSE stream (`snapshot` first, then scoped events; supports `Last-Event-ID`)
