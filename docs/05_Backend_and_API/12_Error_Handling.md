# Error Handling

| Field | Value |
|---|---|
| Document ID | PLAN-API-12 |
| Title | Error Handling |
| Version | 0.2.0 |
| Status | Draft – for review |
| Date | 2026-12-21 |
| Owner | Individual Developer (Project Owner) |
| Applies to | FarmTwin – Smart Agricultural Rover |

## Revision history

| Version | Date | Author | Change |
|---|---|---|---|
| 0.1.0 | 2026-12-21 | Developer | Skeleton created |
| 0.2.0 | 2026-12-21 | Developer | Consolidated from SEC-API, FT-DOC-11 (DEC-014) |

## Error handling contract

| Case | Status | Body |
|---|---|---|
| Missing or invalid token | 401 | `{"error": "unauthorized"}` |
| Wrong role or object permission | 403 | `{"error": "forbidden"}` |
| Unknown object for this user | 404 | `{"error": "not_found"}` |
| Validation failure | 422 | field error list, no internal detail |
| Rate or size limit | 429 / 413 | short message with retry hint where allowed |
| Safety interlock refusal | 409 | `{"error": "stopped_safety", "reason": "..."}` |
| Server fault | 500 | `{"error": "internal_error"}` plus log correlation ID |

## Backend cases

| Case | Handling |
|---|---|
| Malformed MQTT message | Reject, log topic and message ID; no retry |
| Broker down | Backend keeps running; reconnects with backoff; health reports disconnected; commands fail clearly |
| AI service down | 503 to UI with clear message; no partial result stored |
| Command timeout | Command failed; stop command published; alert if configured |
| WebSocket disconnect | Client reconnects and re-subscribes |

Log rules: UTC time, device ID, component ID, request or command ID; never passwords or secrets.

## Sources and status

- Source: SEC-API, FT-DOC-11. Full ID tables stay in the source until the merge is complete.
- This document is `Draft – for review`. Nothing is `Implemented` or `Tested`.
