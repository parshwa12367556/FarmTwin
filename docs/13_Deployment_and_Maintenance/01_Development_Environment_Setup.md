# Development Environment Setup

| Field | Value |
|---|---|
| Document ID | PLAN-DEP-01 |
| Title | Development Environment Setup |
| Version | 0.2.0 |
| Status | Draft – for review |
| Date | 2026-12-21 |
| Owner | Individual Developer (Project Owner) |
| Applies to | FarmTwin – Smart Agricultural Rover |

## Revision history

| Version | Date | Author | Change |
|---|---|---|---|
| 0.1.0 | 2026-12-21 | Developer | Skeleton created |
| 0.2.0 | 2026-12-21 | Developer | Consolidated from FT-DOC-20, ADR-001 (DEC-014) |

## Development environment (planned)

| Item | Value | Status |
|---|---|---|
| OS | Windows laptop, one user, 8 GB RAM | Approved baseline |
| Frontend toolchain | Node.js with Next.js, React, TypeScript (ADR-001); versions to be pinned in PH-02 | To be verified |
| Backend | Python with FastAPI, SQLAlchemy, Paho-MQTT; pinned `requirements.txt` | Approved baseline |
| AI service | Python local FastAPI service; PyTorch or TensorFlow per DEC-002 | Pending decision |
| Database | SQLite only, `FarmTwin.db` in protected data folder | Approved baseline |
| Broker | Mosquitto local on port 1883 | Proposed design |
| Training | Google Colab (offline step) | Approved baseline |

## Rules

- No paid service is required. Everything runs locally.
- Install steps with exact commands are written in PH-02/PH-03 and copied to `14_Final_Report_and_Delivery/07_Installation_and_Setup_Manual.md`.
- Memory use of Next.js dev server plus backend must be measured on 8 GB (To be verified).
- No tool or package is installed yet; `requirements.txt` is empty.

## Sources and status

- Source: FT-DOC-20, ADR-001. Full ID tables stay in the source until the merge is complete.
- This document is `Draft – for review`. Nothing is `Implemented` or `Tested`.
