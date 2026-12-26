# M07 Security Controls

- M01 authentication and RBAC reused (`dashboard:view` on user endpoints, `history:view` on location history, `settings:manage` + administrator role + password re-authentication on boundary/sensor verification).
- Device authentication via `X-Device-Id` / `X-Device-Secret` (M02).
- Dedicated per-user read (`FT_LOCATION_RATE_LIMIT_PER_MINUTE`), per-device+IP ingest (`FT_LOCATION_INGEST_RATE_LIMIT_PER_MINUTE`), and device-auth rate limiting.
- Dedicated body size limit (`FT_LOCATION_TELEMETRY_MAX_REQUEST_BODY_BYTES`, default 4096 bytes) on `/api/v1/devices/{device_id}/location`.
- Client IP forwarded via `client_ip_from_request` for rate limiting and audit logging.
- Farmer ownership enforced on farm boundaries and zones; sensor position zone references are rejected with 404 unless the caller owns both a farm boundary and the target zone.
- Object-level authorization on robot locations and sensor positions (404 on unauthorized access).
- Interim SSE stream (`/api/v1/farms/location/stream`) filters events strictly by `accessible_robot_ids`, preventing cross-farmer location leakage, and strips internal routing fields.
- Replay protection via unique `(device_id, message_id)` constraint with `IntegrityError` mapped to 409 `replay_detected`.
- Timestamp skew validation using `FT_HEARTBEAT_MAX_CLOCK_SKEW_SECONDS`.
- Strict polygon validation rejecting invalid vertex counts, consecutive/non-consecutive duplicates, collinear/self-intersecting segments, and zero-area polygons.
- Audit logging for boundary, zone, GPS, replay, and sensor position events.
