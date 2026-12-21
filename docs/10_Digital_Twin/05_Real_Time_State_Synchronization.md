# Real Time State Synchronization

| Field | Value |
|---|---|
| Document ID | PLAN-TW-05 |
| Title | Real Time State Synchronization |
| Version | 0.2.0 |
| Status | Draft – for review |
| Date | 2026-12-21 |
| Owner | Individual Developer (Project Owner) |
| Applies to | FarmTwin – Smart Agricultural Rover |

## Revision history

| Version | Date | Author | Change |
|---|---|---|---|
| 0.1.0 | 2026-12-21 | Developer | Skeleton created |
| 0.2.0 | 2026-12-21 | Developer | Consolidated from FT-DOC-12, SEC-TWIN (DEC-014) |

## State synchronization

```mermaid
sequenceDiagram
    participant FW as Device / simulator
    participant BR as Broker
    participant MQ as Backend MQTT client
    participant ING as Ingest
    participant ST as Live state
    participant WS as WebSocket
    participant DT as Digital Twin
    FW->>BR: telemetry / event / ACK
    BR->>MQ: deliver
    MQ->>ING: validate and store
    ING->>ST: update snapshot
    ST->>WS: state event
    WS->>DT: event for allowed device only
    DT->>DT: update indicators; no position math
```

Figure PLAN-TW-05-1: Twin sync event path. Source: `diagrams/digital_twin/PLAN-TW-05_Fig-1.mmd`.

(Placeholder diagram ref; source file to be created with the Twin work.)

## Rules

- One shared event stream feeds dashboard, Twin and map; values agree.
- Only server state changes the Twin; client-side edits, forged events or direct state posts are refused.
- Movement display changes only on command state event or device report; `sent` is not motion.
- Stale handling: when the device is offline, keep the last value with a stale mark.
- Update delay target <= 2 s; measured value to be recorded (NFR-PERF-01, FR-M11-06).

## Sources and status

- Source: FT-DOC-12, SEC-TWIN. Full ID tables stay in the source until the merge is complete.
- This document is `Draft – for review`. Nothing is `Implemented` or `Tested`.
