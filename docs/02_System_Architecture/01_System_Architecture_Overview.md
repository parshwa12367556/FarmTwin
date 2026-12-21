# System Architecture Overview

| Field | Value |
|---|---|
| Document ID | PLAN-ARCH-01 |
| Title | System Architecture Overview |
| Version | 0.2.0 |
| Status | Draft – for review |
| Date | 2026-12-21 |
| Owner | Individual Developer (Project Owner) |
| Applies to | FarmTwin – Smart Agricultural Rover |

## Revision history

| Version | Date | Author | Change |
|---|---|---|---|
| 0.1.0 | 2026-12-21 | Developer | Skeleton created |
| 0.2.0 | 2026-12-21 | Developer | Consolidated from FT-DOC-09 (DEC-014) |

## Principles

| ID | Principle |
|---|---|
| AP-01 | One data path for simulated and real devices (same MQTT schema) |
| AP-02 | Safety is local first; backend repeats interlocks; stop is the safe state |
| AP-03 | Honest labels: measured or simulated; sent, acknowledged or failed |
| AP-04 | Modular monolith backend (FastAPI); separate local AI service |
| AP-05 | Offline-first demo |
| AP-06 | Traceability by ID |
| AP-07 | No unverified claims |
| AP-08 | Local tools on 8 GB |

## Layers

Field hardware -> ESP32 firmware -> MQTT broker -> backend services (ingest, command, safety, irrigation, alert, state, WebSocket) -> SQLite `FarmTwin.db` -> Next.js dashboard; AI service called on localhost.

## Source-of-truth rules

Only the device or simulator produces telemetry. The backend never edits measured values. Command state changes only on publish, ACK, timeout or safety stop. Position comes only from GPS. AI results are stored with model version, confidence and abstain flag. Advisory text comes only from stored verified entries.

Details: FT-DOC-09, Sections 3–8.

## Sources and status

- Source: FT-DOC-09. Full ID tables stay in the source until the merge is complete.
- This document is `Draft – for review`. Nothing is `Implemented` or `Tested`.
