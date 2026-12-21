# Hardware Architecture

| Field | Value |
|---|---|
| Document ID | PLAN-HW-01 |
| Title | Hardware Architecture |
| Version | 0.2.0 |
| Status | Draft – for review |
| Date | 2026-12-21 |
| Owner | Individual Developer (Project Owner) |
| Applies to | FarmTwin – Smart Agricultural Rover |

## Revision history

| Version | Date | Author | Change |
|---|---|---|---|
| 0.1.0 | 2026-12-21 | Developer | Skeleton created |
| 0.2.0 | 2026-12-21 | Developer | Consolidated from FT-DOC-10 (DEC-014) |

## Hardware subsystems (proposed; nothing purchased)

| ID | Subsystem | Main parts | Status |
|---|---|---|---|
| HW-01 | Controller | ESP32 DevKit V1 | Approved baseline |
| HW-02 | Motor drive | 2 x BTS7960, 4 x 12V geared DC motors, 4-wheel chassis | To be verified |
| HW-03 | Soil sensing | Capacitive soil moisture; soil pH sensor + interface | To be verified |
| HW-04 | Weather sensing | DHT22; rain sensor | To be verified |
| HW-05 | Position | NEO-6M GPS | To be verified |
| HW-06 | Obstacle | Ultrasonic sensor | To be verified |
| HW-07 | Water monitoring | Tank level sensor; flow sensor | To be verified |
| HW-08 | Irrigation | 12V pump, tank, 2–4 nozzles, relay or MOSFET driver | To be verified |
| HW-09 | Power | Solar panel, charge controller, 12V battery, buck converters, fuses, master disconnect | To be verified |
| HW-10 | Safety | Latching emergency stop, fuses, low-battery sensing | To be verified |

## Key constraints

- ESP32 GPIO is 3.3V and not 5V tolerant; level shifting or divider on 5V returns.
- Latching E-stop sits in the actuator power path.
- All ratings, currents, pins and wire sizes are `To be verified`.
- Power tree and block diagrams: FT-DOC-10.

## Sources and status

- Source: FT-DOC-10. Full ID tables stay in the source until the merge is complete.
- This document is `Draft – for review`. Nothing is `Implemented` or `Tested`.
