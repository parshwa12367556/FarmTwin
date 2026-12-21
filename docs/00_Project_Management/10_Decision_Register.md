# Decision Register

| Field | Value |
|---|---|
| Document ID | PLAN-PM-10 |
| Title | Decision Register |
| Version | 0.2.0 |
| Status | Draft – for review |
| Date | 2026-12-21 |
| Owner | Individual Developer (Project Owner) |
| Applies to | FarmTwin – Smart Agricultural Rover |

## Revision history

| Version | Date | Author | Change |
|---|---|---|---|
| 0.1.0 | 2026-12-21 | Developer | Skeleton created |
| 0.2.0 | 2026-12-21 | Developer | Consolidated from FT-PM-03 (DEC-014) |

## Resolved decisions

| ID | Decision | Date |
|---|---|---|
| ADR-001 (closed DEC-004) | Final stack; SQLite only in all modules (`FarmTwin.db`); SQLAlchemy; controlled migrations; database rules DBR-01..DBR-10; MongoDB and others excluded; large files on protected filesystem with metadata in SQLite | 2026-12-21 |
| DEC-014 | Numbered documentation tree is the working structure for Batch 4 and later; existing content is consolidated into it | 2026-12-21 |
| BAS-09 | Security-by-design baseline (SEC-001..SEC-363) is mandatory acceptance | 2026-12-21 |
| BAS-10 | Database rules (ADR-001) | 2026-12-21 |

## Open decisions

| ID | Topic | Status |
|---|---|---|
| DEC-001 | Batch placement of FT-DOC-13 and FT-DOC-14 | Pending |
| DEC-002 | Training framework: PyTorch or TensorFlow | Pending |
| DEC-003 | Broker host: local vs cloud | Pending |
| DEC-005 | Simulator vs fixture replay | Pending |
| DEC-006 | WebSocket transport | Pending |
| DEC-007 | User role and token model | Pending |
| DEC-008 | Next.js delivery: local Next.js server (port 3000) or static export served by FastAPI | Pending |
| DEC-009 | AI inference location: local service or cloud | Pending |
| DEC-010 | Hardware purchase trigger | Pending |
| DEC-011 | Link between `10_Security/` and `15_Security_and_Privacy/` | Pending |
| DEC-012 | Password hash: Argon2id or bcrypt | Pending |
| DEC-013 | Security tool set and timing | Pending |

## Notes

- Full text, options and recommendations: FT-PM-03, Sections 3–4.
- Approved baselines: BAS-01..BAS-10. Work follows a resolved decision unless a formal architecture decision changes it.

## Sources and status

- Source: FT-PM-03. Full ID tables stay in the source until the merge is complete.
- This document is `Draft – for review`. Nothing is `Implemented` or `Tested`.
