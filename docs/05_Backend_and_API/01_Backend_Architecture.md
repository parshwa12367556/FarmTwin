# Backend Architecture

| Field | Value |
|---|---|
| Document ID | PLAN-API-01 |
| Title | Backend Architecture |
| Version | 0.2.0 |
| Status | Draft – for review |
| Date | 2026-12-21 |
| Owner | Individual Developer (Project Owner) |
| Applies to | FarmTwin – Smart Agricultural Rover |

## Revision history

| Version | Date | Author | Change |
|---|---|---|---|
| 0.1.0 | 2026-12-21 | Developer | Skeleton created |
| 0.2.0 | 2026-12-21 | Developer | Consolidated from FT-DOC-11 (DEC-014) |

## Backend architecture (modular monolith, FastAPI)

| Layer | Contents | Rule |
|---|---|---|
| API routers | One router file per module group; Pydantic schemas | No business logic; role check on each route; validate input |
| Services | C-INGEST, C-CMD, C-SAFE, C-IRR, C-ALERT, C-STATE, C-AIREST | Own the rules; no direct HTTP or SQL |
| Repositories | One per table group | All queries here; bound parameters only |
| Models | SQLAlchemy tables and Pydantic schemas | UTC timestamps; source and schema version fields |
| Integrations | C-MQTT (Paho thread), C-WS, AI HTTP client | Use timeouts; catch errors; never block the event loop |

## Background jobs

Command timeout monitor; device offline monitor; alert cooldown cleaner; stale sensor monitor. Intervals come from settings, not hard-coded.

## Rules

- One FastAPI process on port 8000 serves REST and WebSocket `/ws` and calls the local AI service on port 8001.
- The AI service never writes the database; C-AIREST stores AI results in `FarmTwin.db`.
- Interlocks are checked in the backend as a second layer; firmware remains the first safety layer.
- Full detail: FT-DOC-11, Sections 3–5.

## Sources and status

- Source: FT-DOC-11. Full ID tables stay in the source until the merge is complete.
- This document is `Draft – for review`. Nothing is `Implemented` or `Tested`.
