# Stakeholder Analysis

| Field | Value |
|---|---|
| Document ID | PLAN-REQ-01 |
| Title | Stakeholder Analysis |
| Version | 0.2.0 |
| Status | Draft – for review |
| Date | 2026-12-21 |
| Owner | Individual Developer (Project Owner) |
| Applies to | FarmTwin – Smart Agricultural Rover |

## Revision history

| Version | Date | Author | Change |
|---|---|---|---|
| 0.1.0 | 2026-12-21 | Developer | Skeleton created |
| 0.2.0 | 2026-12-21 | Developer | Consolidated from FT-DOC-06, FT-DOC-16 (DEC-014) |

## Actors and roles

| Actor | Type | Main needs | Access level |
|---|---|---|---|
| Viewer (farmer) | Human | See live soil, weather, water, power, Twin, map, history, reports | Read-only |
| Operator | Human | Move rover, switch pump, upload images, get fertilizer advice, handle alerts | Viewer rights plus control |
| Administrator | Human | Manage users, devices, thresholds, irrigation settings, simulator tests | All rights |
| Agronomy Advisor | Human | Review AI results and sourced advisory | View AI and advisory (proposed, DEC-007) |
| Device | System | Send telemetry, status, ACK, events; receive commands | Own MQTT subtree only |
| Simulator | System | Same as device, source `simulated` | Own MQTT subtree only |
| AI Service | System | Answer inference, fertilizer, advisory requests | Localhost HTTP only |

## Conflicts and rules

- Operator wants quick control; safety requires interlocks, ACK and timeout. Safety wins; the UI shows why a command was refused.
- AI output can be wrong; the advisor and farmer need confidence, abstain and limitation text. Never call a result a confirmed diagnosis.
- Administrator changes must be logged. A user cannot change their own role.
- Full stakeholder table (STK-01..STK-06) and context diagram: FT-DOC-06.

## Sources and status

- Source: FT-DOC-06, FT-DOC-16. Full ID tables stay in the source until the merge is complete.
- This document is `Draft – for review`. Nothing is `Implemented` or `Tested`.
