# Irrigation Hardware

| Field | Value |
|---|---|
| Document ID | PLAN-HW-07 |
| Title | Irrigation Hardware |
| Version | 0.2.0 |
| Status | Draft – for review |
| Date | 2026-12-21 |
| Owner | Individual Developer (Project Owner) |
| Applies to | FarmTwin – Smart Agricultural Rover |

## Revision history

| Version | Date | Author | Change |
|---|---|---|---|
| 0.1.0 | 2026-12-21 | Developer | Skeleton created |
| 0.2.0 | 2026-12-21 | Developer | Consolidated from FT-DOC-10, SEC-HW (DEC-014) |

## Irrigation hardware (proposed)

| Part | Role | Status |
|---|---|---|
| 12V water pump | Moves clean water | To be verified |
| Relay or MOSFET driver | Switches pump from ESP32 GPIO (3.3V control, 12V load) | To be verified |
| Water tank | Holds clean water | To be verified |
| 2–4 nozzles | Apply water | To be verified |
| Tank level sensor | Blocks pump when low | To be verified |
| Flow sensor | Measures flow; supports volume and flow faults | To be verified |

## Safety and interlock rules

1. Pump blocked when tank is below minimum level.
2. Maximum continuous run time enforced in firmware and backend.
3. Pump stops on command timeout or link loss.
4. Flow expected when pump is on; no flow with pump on (or flow with pump off) raises a fault.
5. E-stop cuts pump power; no auto-resume after any stop.
6. Clean water only. No fertilizer or chemical injection. No automatic chemical spraying.
7. Flyback protection on the pump driver; separate pump wiring from electronics.

All electrical values are `To be verified`. Fuse, wire and driver rating: Batch 5.

## Sources and status

- Source: FT-DOC-10, SEC-HW. Full ID tables stay in the source until the merge is complete.
- This document is `Draft – for review`. Nothing is `Implemented` or `Tested`.
