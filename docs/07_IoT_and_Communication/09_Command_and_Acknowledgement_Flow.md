# Command and Acknowledgement Flow

| Field | Value |
|---|---|
| Document ID | PLAN-IOT-09 |
| Title | Command and Acknowledgement Flow |
| Version | 0.2.0 |
| Status | Draft – for review |
| Date | 2026-12-21 |
| Owner | Individual Developer (Project Owner) |
| Applies to | FarmTwin – Smart Agricultural Rover |

## Revision history

| Version | Date | Author | Change |
|---|---|---|---|
| 0.1.0 | 2026-12-21 | Developer | Skeleton created |
| 0.2.0 | 2026-12-21 | Developer | Consolidated from FT-DOC-12 (DEC-014) |

## Command lifecycle

| State | Meaning |
|---|---|
| `pending` | Command created, not yet published |
| `sent` | Published to `cmd`; not proof of action |
| `acknowledged` | Device confirmed with ACK `accepted` or `executed` |
| `rejected` | Device or backend refused (reason recorded) |
| `failed` | Timeout or error; stop command published |
| `stopped_safety` | Stopped by interlock or E-stop |

## Flow

Dashboard -> API -> command service -> safety checks -> publish -> device validates -> ACK -> command state update -> WebSocket -> UI.

## Rules

1. Only `acknowledged` proves the device replied. `sent` is never shown as done.
2. One active movement command per device; a new one is rejected while one is unacknowledged.
3. No ACK before timeout: mark failed, publish stop command.
4. Commands carry `expires_at`; expired or unknown command IDs are rejected and logged.
5. Only the target device topic is used; ACLs stop routing to others.
6. After any safety stop, a new explicit command is needed.

Sequences: FT-DOC-18 SEQ-03 and SEQ-04.

## Sources and status

- Source: FT-DOC-12. Full ID tables stay in the source until the merge is complete.
- This document is `Draft – for review`. Nothing is `Implemented` or `Tested`.
