# Relationships and Constraints

| Field | Value |
|---|---|
| Document ID | PLAN-DB-05 |
| Title | Relationships and Constraints |
| Version | 0.2.0 |
| Status | Draft – for review |
| Date | 2026-12-21 |
| Owner | Individual Developer (Project Owner) |
| Applies to | FarmTwin – Smart Agricultural Rover |

## Revision history

| Version | Date | Author | Change |
|---|---|---|---|
| 0.1.0 | 2026-12-21 | Developer | Skeleton created |
| 0.2.0 | 2026-12-21 | Developer | Consolidated from SEC-DB (DEC-014) |

## Integrity constraints (design)

| Data | Constraint | Purpose |
|---|---|---|
| Device | Unique `device_id`; not-null name and type | No duplicate device identity |
| User | Unique username; role in allowed list; password hash not empty | Login integrity |
| Telemetry | Unique (`device_id`, `msg_id`); UTC time not null; `source` in measured or simulated | Duplicate stored once |
| Command | Unique `command_id`; state in allowed list; expiry time | Single-use command ID |
| ACK | Matched to a command ID; a second ACK does not change a closed command | Duplicate or late ACK ignored |
| Alert | State in open, acknowledged, cleared | Clear alert states |
| Safety log | UTC time not null; append only from services | Audit trail |
| AI result | Model name, version, confidence, abstain flag not null | Honest AI record |
| Foreign keys | Telemetry, command, alert, AI result reference device; AI result references user | No orphan rows |
| Indexes | Timestamp on telemetry; device and time on commands and alerts | Query time targets |

## Enforcement

- `PRAGMA foreign_keys=ON` on every connection.
- Multi-step changes (command state, irrigation event, alert state) are one transaction.
- Constraints are created by tracked migrations, not by hand edits.

Full ER diagram and table list are written in `02_Entity_Relationship_Diagram.md`, `03_Database_Schema.md` and `04_Table_and_Field_Dictionary.md` in Batch 4. Status: design only; not implemented or tested.

## Sources and status

- Source: SEC-DB. Full ID tables stay in the source until the merge is complete.
- This document is `Draft – for review`. Nothing is `Implemented` or `Tested`.
