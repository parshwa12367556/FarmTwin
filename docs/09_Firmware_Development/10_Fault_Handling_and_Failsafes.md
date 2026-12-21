# Fault Handling and Failsafes

| Field | Value |
|---|---|
| Document ID | PLAN-FW-10 |
| Title | Fault Handling and Failsafes |
| Version | 0.2.0 |
| Status | Draft – for review |
| Date | 2026-12-21 |
| Owner | Individual Developer (Project Owner) |
| Applies to | FarmTwin – Smart Agricultural Rover |

## Revision history

| Version | Date | Author | Change |
|---|---|---|---|
| 0.1.0 | 2026-12-21 | Developer | Skeleton created |
| 0.2.0 | 2026-12-21 | Developer | Consolidated from FT-DOC-12, SEC-HW, FR-M17 (DEC-014) |

## Failsafe rules

| Event | Firmware action | Backend action |
|---|---|---|
| E-stop pressed | Hardware cuts actuator power; publish `estop_active` if sense input exists | Record safety event, alert, block actuator commands, show E-stop |
| E-stop released/reset | Publish `estop_reset`; stay stopped | Clear E-stop, keep actuators stopped; no auto-resume |
| Obstacle within limit | Stop motors locally; publish `obstacle_stop` | Alert, state stopped, disable movement |
| Command timeout / no valid command | Stop actuators after deadman timeout | Mark command failed, publish stop |
| Link lost | Deadman stop; reconnect and stay stopped | Offline flag, fail pending commands, alert |
| Low battery | Stop actuators locally; publish event | Alert, block new motor and pump commands |
| Tank below minimum | Block pump; publish event | Alert, pump off command if on |
| Flow missing with pump on, or flow with pump off | Stop pump if needed; publish fault | Fault alert, log |
| Malformed/expired/unknown command | Reject; ACK `rejected`; log | Ignore late ACK; command stays rejected/failed |
| Boot or reset | All outputs off; no motion or pump from stored state | Device online on status; state shown |

Rule: after any stop the device needs an on-site reset (for E-stop) and a new explicit operator command. Verified later by ST-FW-01..05 and ST-ESTOP-01..02. Status: design only.

## Sources and status

- Source: FT-DOC-12, SEC-HW, FR-M17. Full ID tables stay in the source until the merge is complete.
- This document is `Draft – for review`. Nothing is `Implemented` or `Tested`.
