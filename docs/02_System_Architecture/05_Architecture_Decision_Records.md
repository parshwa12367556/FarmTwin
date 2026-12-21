# Architecture Decision Records

| Field | Value |
|---|---|
| Document ID | PLAN-ARCH-05 |
| Title | Architecture Decision Records |
| Version | 0.2.0 |
| Status | Draft – for review |
| Date | 2026-12-21 |
| Owner | Individual Developer (Project Owner) |
| Applies to | FarmTwin – Smart Agricultural Rover |

## Revision history

| Version | Date | Author | Change |
|---|---|---|---|
| 0.1.0 | 2026-12-21 | Developer | Skeleton created |
| 0.2.0 | 2026-12-21 | Developer | Consolidated from FT-PM-03, ADR-001 (DEC-014) |

## Architecture decision records

| ID | Title | Status | Summary |
|---|---|---|---|
| ADR-001 | Technology Stack | Approved (2026-12-21) | Final stack; SQLite only; DBR-01..DBR-10; closes DEC-004. Detail: `03_System_Architecture/ADR-001-Technology-Stack.md`. |
| DEC-014 | Documentation structure | Approved (2026-12-21) | Numbered tree is the working structure for Batch 4 and later. |

## Open decisions that change architecture

| ID | Topic | Current proposal |
|---|---|---|
| DEC-001 | Batch placement of FT-DOC-13/14 | Batch 6 |
| DEC-002 | Training framework | PyTorch |
| DEC-003 | Broker host | Local Mosquitto |
| DEC-005 | Simulator approach | MQTT simulator, same schema |
| DEC-006 | WebSocket transport | FastAPI native WebSocket |
| DEC-007 | Roles and tokens | Multi-user with roles, JWT |
| DEC-008 | Next.js delivery | Static export served by FastAPI (proposed) |
| DEC-009 | AI inference location | Local inference service |
| DEC-010 | Hardware purchase trigger | After PH-09 |
| DEC-011 | Security folder link | New folder maps to FT-DOC-44..49 |
| DEC-012 | Password hash | Argon2id |
| DEC-013 | Security tools | Gitleaks, Bandit, pip-audit, npm audit, ZAP baseline |

## Rule

A decision stays `Pending decision` until the owner approves one option in writing (FT-PM-03).

## Sources and status

- Source: FT-PM-03, ADR-001. Full ID tables stay in the source until the merge is complete.
- This document is `Draft – for review`. Nothing is `Implemented` or `Tested`.
