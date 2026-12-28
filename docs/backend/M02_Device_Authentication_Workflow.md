# M02 – Device Authentication and Heartbeat Workflow

| Field | Value |
|---|---|
| Document ID | M02-WF-AUTH |
| Title | M02 Device Authentication and Heartbeat Workflow |
| Version | 1.0.0 |
| Status | Implemented and tested |
| Date | 2026-12-23 |

## 1. Credential lifecycle

1. Administrator calls `POST /api/v1/devices` with `current_password`.
2. The service generates `device_id` (`dev-` + 16 random hex characters) and a
   random 256-bit secret (`secrets.token_urlsafe(32)`).
3. Only the HMAC-SHA-256 digest of the secret is stored in `device_credentials`.
   Existing SHA-256 digests remain accepted for compatibility, and new and
   rotated credentials use keyed digests.
4. The plaintext secret is returned once in the registration response. It is
   never stored, logged, placed in audit metadata, or returned by any later
   endpoint.
5. Repeated calls to the API cannot recover the secret. If it is lost, the
   administrator calls credential rotation.

### Rotation

- `POST /api/v1/devices/{device_id}/credentials/rotate` requires administrator
  role, `devices:manage`, and current password.
- The device must be active (`409 conflict` otherwise).
- Existing active credentials are marked revoked (`credential_rotated`) and a
  new active credential is inserted in the same transaction.
- The new plaintext secret is returned once. The old secret is rejected
  immediately.

### Revocation

- `POST /api/v1/devices/{device_id}/credentials/revoke` marks all active
  credentials revoked (`credential_revoked` or supplied reason) and returns the
  count. It is audited.
- Disabling a device (`PATCH .../status` with `inactive`) also revokes active
  credentials (`device_disabled`) and releases its active robot association.
- Reactivating the device does not restore an old secret; the administrator
  must rotate the credential to issue a new secret.

### Credential metadata

- `GET /api/v1/devices/{device_id}/credentials` returns status, creation time,
  last-used time and revocation metadata only. Hashes and plaintext are never
  returned.

## 2. Heartbeat authentication

Endpoint: `POST /api/v1/devices/{device_id}/heartbeat`

Required headers:

- `X-Device-Id`: must equal the path `device_id`.
- `X-Device-Secret`: plaintext secret for the device's active credential.

Body:

- `message_id` (required, 8–64 characters, `[A-Za-z0-9_.:-]+`) — unique per
  device; used for replay protection.
- `device_timestamp` (optional ISO datetime; allowed skew controlled by
  `FT_HEARTBEAT_MAX_CLOCK_SKEW_SECONDS`, default 300).
- `firmware_version` (optional, safe pattern, max 50 characters).

Validation order:

1. Per-IP device authentication rate limit and per-device+IP heartbeat rate
   limit (`429 rate_limited` with `Retry-After`).
2. Request body schema validation (`422`).
3. Verify headers, device, active credential, device active status and secret
   hash using constant-time comparison.
4. Any authentication failure writes a `device_auth_failed` audit event with a
   generic reason code (never the secret) and returns the same generic body
   `{"error": "invalid_device_credentials"}` with HTTP 401.
5. Reject timestamp outside allowed skew with `422 validation_error`.
6. Insert heartbeat history row. The unique `(device_id, message_id)` constraint
   rejects a replay/duplicate with `409 replay_detected`; the transaction is
   rolled back and a `device_heartbeat_replayed` audit event is written.
7. On success, update `devices.last_seen_at`, `devices.last_ip`, optional
   `devices.firmware_version`, and credential `last_used_at`; commit and return
   accepted online response.

## 3. Online/offline calculation

A device is online only when all are true:

- `devices.status == "active"`;
- `last_seen_at` is not null;
- `last_seen_at` is within `FT_HEARTBEAT_TIMEOUT_SECONDS` of the current UTC
  time.

A newly registered device has no `last_seen_at`, so it reports offline until a
valid heartbeat is accepted. No code marks a device online just because it is
registered. When the timeout elapses, reads report `online=false`,
`connectivity_status="offline"`, and `seconds_since_last_seen` above the
timeout. The device list supports `online=true` / `online=false` filters.

The device status endpoint (`GET /api/v1/devices/{device_id}/status`) returns
registration status, online state, last-seen time, timeout value, seconds since
last seen, firmware version and current robot association.

## 4. Replay and repeated-request handling

- Same `message_id` for the same device is rejected with `409 replay_detected`
  and does not change device state or add a second history row.
- Same `message_id` on a different device is allowed because uniqueness is per
  device.
- Concurrent duplicate heartbeats are serialized by SQLite and the unique
  constraint; the concurrency test confirms one success and three rejections.
- Concurrent distinct heartbeats for one device all succeed and store one row
  each.
