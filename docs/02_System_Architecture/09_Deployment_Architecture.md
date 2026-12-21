# Deployment Architecture

| Field | Value |
|---|---|
| Document ID | PLAN-ARCH-09 |
| Title | Deployment Architecture |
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

## Environments

| ID | Environment | Use |
|---|---|---|
| ENV-01 | Windows laptop, 8 GB | Development and simulator tests |
| ENV-02 | Google Colab | Dataset checks and training (offline step) |
| ENV-03 | Laptop offline | Demo |
| ENV-04 | Laptop + rover over Wi-Fi/hotspot | Hardware tests (PH-13, PH-14) |
| ENV-05 | Cloud (optional) | Only if local needs exceed the laptop |

ADR-001 applies to every environment: SQLite only (`FarmTwin.db`).

## Processes and ports

| Process | Port | Purpose |
|---|---|---|
| Mosquitto | 1883 (localhost; LAN only with auth) | MQTT broker |
| Backend `farmtwin-api` | 8000 | REST API, WebSocket, MQTT client |
| AI service `farmtwin-ai` | 8001 (localhost only) | Inference, fertilizer rules, advisory |
| Next.js frontend | 3000 proposed, or static export on 8000 | Dashboard (DEC-008 pending) |
| Simulator | outbound only | Simulated device |
| Browser | — | Dashboard, Twin, map, charts |

## Start order

1. Mosquitto. 2. Backend (runs migrations). 3. AI service. 4. Frontend (per DEC-008). 5. Browser. 6. Simulator or rover. 7. Check `/health`.

No port is open to the internet. Details: FT-DOC-20.

## Sources and status

- Source: FT-DOC-20. Full ID tables stay in the source until the merge is complete.
- This document is `Draft – for review`. Nothing is `Implemented` or `Tested`.
