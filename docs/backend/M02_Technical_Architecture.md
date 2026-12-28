# M02 – Technical Architecture

| Field | Value |
|---|---|
| Document ID | M02-ARCH |
| Title | M02 Robot and Device Management Technical Architecture |
| Version | 1.0.0 |
| Status | Implemented and tested |
| Date | 2026-12-23 |

## 1. Layering

M02 follows the M01 layered monolith:

- HTTP router: `app/modules/m02_devices/router.py` — validation, dependency
  guards, no business logic.
- Services: `app/services/robot_service.py`, `device_service.py`,
  `heartbeat_service.py`, `reauthentication.py`.
- Repositories: `app/repositories/robot_repo.py`, `device_repo.py` — SQLAlchemy
  parameterised queries only.
- Models: `app/models/robot.py`, `device.py` — six SQLite tables.
- Schemas: `app/schemas/robot.py`, `device.py` — strict Pydantic models
  (`extra="forbid"` where requests are accepted).
- Core helpers: `app/core/device_security.py`; config and rate limit additions
  in `app/core/config.py` and `app/core/rate_limit.py`.
- Audit: existing append-only `audit_service` and `auth_audit_events` table.

The router is mounted in `app/main.py` under `/api/v1` beside M01.

## 2. Key design decisions

| Decision | Choice | Reason |
|---|---|---|
| Reuse M01 permissions | Writes use `devices:manage`; reads use `dashboard:view`/`history:view`; no new permission rows | Preserves M01 seed and existing tests; matches approved permission matrix |
| Admin-only writes | Service checks actor role is `administrator` in addition to `devices:manage` | Enforces SEC-304 even if a role is granted the permission later |
| Re-authentication | Every M02 administrative write requires the administrator's current password | SEC-305; reuses M01 password verification |
| Public identifiers | `robot_uid` (`rb-` + 16 hex) and `device_id` (`dev-` + 16 hex) generated server-side | Does not expose internal numeric primary keys |
| Object access | Administrator sees all; other roles see only robots assigned to them and devices on those robots | SEC-327; prevents IDOR |
| Credential storage | Random 256-bit secret; HMAC-SHA-256 stored in `device_credentials`; legacy SHA-256 compatibility; constant-time compare | High entropy permits keyed fast digest; heartbeats need low latency |
| One active credential per device | Partial unique index where `revoked_at IS NULL`; rotation revokes old row and inserts new row in one transaction | Prevents multiple live credentials; preserves metadata history |
| One active robot per device | Partial unique index where `released_at IS NULL`; robots may have multiple devices | Prevents duplicate active association; keeps history rows |
| Replay protection | Heartbeat `message_id` required, unique per device | Repeated or replayed heartbeat gets `409 replay_detected` before state change |
| Connectivity | Derived from `status == active` and `last_seen_at` within `FT_HEARTBEAT_TIMEOUT_SECONDS` | Registered devices start offline; no false online status |
| Deactivation behaviour | Robot deactivation releases active associations; device deactivation revokes credentials and releases association | Keeps state consistent; reactivation needs explicit credential rotation |
| Credential display | Plaintext returned once at device registration and rotation only; never in logs, audit metadata or subsequent responses | SEC-314 / FR-M02-05 |
| Heartbeat transport | `X-Device-Id` + `X-Device-Secret` headers separate from M01 bearer tokens | Device identity is distinct from user identity |
| Rate limiting | In-process sliding windows for device auth failures per IP and heartbeats per device+IP; heartbeat body limit 4 KiB | Single-process SQLite design; prevents floods and large bodies |

## 3. Configuration

New environment variables (all have safe defaults; see `.env.example`):

| Variable | Default | Meaning |
|---|---|---|
| `FT_HEARTBEAT_TIMEOUT_SECONDS` | 15 | Device is online only when last accepted heartbeat is within this window |
| `FT_HEARTBEAT_MAX_CLOCK_SKEW_SECONDS` | 300 | Allowed skew if device sends `device_timestamp` |
| `FT_HEARTBEAT_RATE_LIMIT_PER_MINUTE` | 60 | Accepted/invalid heartbeat attempts per device+IP per minute |
| `FT_DEVICE_AUTH_RATE_LIMIT_PER_MINUTE` | 60 | Device auth attempts per IP per minute |
| `FT_HEARTBEAT_MAX_REQUEST_BODY_BYTES` | 4096 | Request body limit for heartbeat path |
| `FT_DEVICE_CONFIG_MAX_BYTES` | 4096 | Maximum encoded JSON configuration size |

## 4. Application flow summaries

- Robot/device reads use the existing M01 bearer token and permission guard,
  then an object-access check inside the service.
- Writes use `require_permission("devices:manage")`, then service-level role
  and re-authentication checks, repository mutation, audit event and one
  transaction commit.
- Heartbeat bypasses the user-token dependency. It applies rate limits, checks
  headers against the active credential hash, inserts heartbeat history (which
  enforces `message_id` uniqueness), updates device last-seen/firmware and
  credential last-used, then commits.
- On duplicate heartbeat, the transaction rolls back, a
  `device_heartbeat_replayed` audit event is written, and the API returns
  `409 replay_detected`.

## 5. Deliberate boundaries

- MQTT broker authentication, ACLs and telemetry ingestion are not part of
  M02. The device identifier and credential record are ready for M12 to use.
- No background offline-monitor thread is added in M02. Online/offline is
  computed against the configured timeout at read time and can be filtered in
  the device list.
- No robot/device delete endpoint exists. Deactivation is used and history is
  retained.
