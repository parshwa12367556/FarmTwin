# Environment Configuration

| Field | Value |
|---|---|
| Document ID | PLAN-DEP-02 |
| Title | Environment Configuration |
| Version | 0.2.0 |
| Status | Draft – for review |
| Date | 2026-12-21 |
| Owner | Individual Developer (Project Owner) |
| Applies to | FarmTwin – Smart Agricultural Rover |

## Revision history

| Version | Date | Author | Change |
|---|---|---|---|
| 0.1.0 | 2026-12-21 | Developer | Skeleton created |
| 0.2.0 | 2026-12-21 | Developer | Consolidated from FT-DOC-20 (DEC-014) |

## Configuration variables (names only)

| Variable | Used by | Purpose |
|---|---|---|
| `FT_DB_URL` | Backend | SQLite file path (`FarmTwin.db`) |
| `FT_SECRET_KEY` | Backend | Token signing |
| `FT_ACCESS_TOKEN_MINUTES` | Backend | Token lifetime |
| `FT_MQTT_HOST`, `FT_MQTT_PORT` | Backend | Broker address |
| `FT_MQTT_USER`, `FT_MQTT_PASSWORD` | Backend | Backend broker account |
| `FT_AI_URL`, `FT_AI_TOKEN` | Backend | AI service address and token |
| `FT_CMD_TIMEOUT_S`, `FT_HEARTBEAT_TIMEOUT_S` | Backend | Timeouts (may move to settings table) |
| `FT_MODEL_DIR`, `FT_KB_DIR` | AI service | Model and knowledge base folders |
| `NEXT_PUBLIC_API_BASE`, `NEXT_PUBLIC_WS_URL` | Frontend | Backend REST and WebSocket addresses |

## Rules

- Values live in ignored env files, never in docs or git. `.gitignore` patterns are still to be added (PH-02).
- `NEXT_PUBLIC_*` values are public by design; never put a secret there.
- Device secrets are stored protected in the backend and broker password file, not in frontend code.
- Timeouts in FT-DOC-12 are proposed starting values, `To be verified`.

## Sources and status

- Source: FT-DOC-20. Full ID tables stay in the source until the merge is complete.
- This document is `Draft – for review`. Nothing is `Implemented` or `Tested`.
