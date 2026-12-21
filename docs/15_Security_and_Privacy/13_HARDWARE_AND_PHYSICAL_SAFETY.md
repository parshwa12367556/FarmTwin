# FarmTwin – Hardware and Physical Safety Analysis

| Field | Value |
|---|---|
| Document ID | SEC-HW |
| Title | Hardware and Physical Safety Analysis |
| Version | 0.1.0 |
| Status | Draft – for review |
| Date | 2026-12-21 |
| Owner | Individual Developer (Project Owner) |
| Applies to | FarmTwin – Smart Agricultural Rover |

## Revision history

| Version | Date | Author | Change |
|---|---|---|---|
| 0.1.0 | 2026-12-21 | Developer | Initial analysis (Stage A, item 13) |

## 1. Purpose and status

This is the Stage A hardware and physical safety analysis. Hardware architecture is in FT-DOC-10 (Batch 3); detailed electrical design and ratings are in FT-DOC-28..35 (Batch 5). **No hardware is purchased, assembled or tested. Every rating is `To be verified`.**

## 2. Hazardous energy and moving parts

| ID | Hazard | Where | Consequence | Primary control |
|---|---|---|---|---|
| HZ-01 | Rotating wheels and motors | Chassis, 4 motors | Pinch or crush injury, run-over | E-stop, chassis clearance, low speed cap, obstacle stop |
| HZ-02 | Pump and water flow | Tank, pump, nozzles | Wet floor, slip, water waste, dry run | Tank minimum level block, maximum run time, flow check |
| HZ-03 | 12V battery energy | Battery, wiring | Short circuit, heat, fire | Fuse on main and branch circuits, master disconnect, wire rating |
| HZ-04 | Solar charging | Panel, charge controller | Overvoltage or reverse current | Charge controller, fuse, correct polarity |
| HZ-05 | Mixed voltage levels (12V, 5V, 3.3V) | Drivers, sensors, ESP32 | Board damage from 5V on a 3.3V pin | Level shifting or divider, interface table, check at assembly |
| HZ-06 | Water near electronics | Tank, pump, wiring | Short circuit | Enclosure, cable routing, keep pump wiring separate |
| HZ-07 | Chemical exposure | — | Toxic exposure | No chemical mixing or spraying hardware or logic. Clean water only. |
| HZ-08 | Software or link failure during motion or pumping | Firmware, MQTT link | Uncontrolled movement or pump run | Deadman timeout, safe stop, backend interlock layer, no auto-resume |
| HZ-09 | Unauthorized command | Network or API | Unsafe movement or pump start | Auth, role check, replay protection, ACLs |
| HZ-10 | Firmware replacement | USB, flash | Bypass of limits | Enclosure, powered-down flashing, secure boot assessment (not claimed) |

## 3. Defence layers (from FT-DOC-09)

| Layer | Controls | Works without the network? |
|---|---|---|
| L1 Physical | Latching E-stop cuts actuator power; master disconnect; fuses; wire and connector rating | Yes |
| L2 Firmware | Command validation, speed cap, pump maximum run time, obstacle stop, low-battery stop, tank-empty block, deadman timeout, default-off outputs, no auto-resume | Yes |
| L3 Backend | Role check, interlock checks before publish, command timeout stop, offline block, alert and safety log | No (adds a second check) |
| L4 Presentation | E-stop and fault state visible; controls disabled while unsafe | No |

Rule: L1 and L2 must remain effective when the laptop, backend, broker or Wi-Fi fail. L3 and L4 never replace them.

## 4. Safety controls

| ID | Control | Requirement | Verification | Status |
|---|---|---|---|---|
| HW-S01 | Emergency stop is a latching switch in the actuator power path | Stops motors and pump directly; state reported if sense input exists | ST-ESTOP-01 | NOT STARTED |
| HW-S02 | No automatic resume after E-stop or safety stop | On-site reset plus a new explicit command is required | ST-ESTOP-02, ST-FW-02 | NOT STARTED |
| HW-S03 | Master battery disconnect | Removes all battery power | Physical check, HR-03 | NOT STARTED |
| HW-S04 | Fuses for main, motor and pump branches | Ratings cover measured current with margin | FT-DOC-31 review, HR-04 | NOT STARTED |
| HW-S05 | 3.3V input limit | No ESP32 pin above 3.3V; level shifting on 5V returns | Pin-by-pin voltage check at assembly, HR-01 | NOT STARTED |
| HW-S06 | Low-battery protection | Stops actuators before battery damage | Simulator threshold test then hardware test, HR-05 | NOT STARTED |
| HW-S07 | Obstacle stop | Stops movement at safe distance | Approach test at low speed, HR-06 | NOT STARTED |
| HW-S08 | Pump interlocks | Blocked on low tank; maximum run time; flow check | ST-FW-02, pump tests with clean water | NOT STARTED |
| HW-S09 | Link loss stop | Actuators stop within deadman timeout | ST-FW-03, ST-MQTT-06 | NOT STARTED |
| HW-S10 | Default outputs off at boot | Motors and pump off after power-up or reset | Boot test | NOT STARTED |
| HW-S11 | Ratings check before first power | Measure or verify voltage, current, thermal limits of every part and wire | FT-DOC-29, FT-DOC-31 checklist | NOT STARTED |
| HW-S12 | Clean water only; no chemical hardware | No chemical path in design or UI | Design review, test plan check | NOT STARTED |

## 5. Safe test prerequisites (before any powered test)

1. Hardware is purchased, inspected and assembled per FT-DOC-35.
2. FT-DOC-29 component verification and FT-DOC-31 power budget are complete with real values, not guesses.
3. Continuity and polarity checks pass; no short between rails.
4. E-stop function test passes with a meter before motors or pump are energised (ST-ESTOP-01).
5. Fuse values match measured or calculated branch currents.
6. Wheels are lifted or the rover is restrained for the first motor test.
7. Pump test uses clean water and a safe drain path.
8. Only the developer or owner is near the rover during powered tests.

## 6. Hardware safety requirements (from FT-DOC-10)

HR-01..HR-12 apply. Summary: no voltage above 3.3V on ESP32 pins; latching E-stop cuts actuator power; master disconnect; fuses; low-battery stop; obstacle stop; timeout or link-loss stop; no auto-resume; clean water only; no chemical spray; wire, fuse and connector ratings cover load with margin; E-stop and disconnect always reachable. Each is `Approved baseline` or `To be verified` as stated in FT-DOC-10; none is tested.

## 7. Threat coverage

| Threat | Answer |
|---|---|
| THR-17 simulator or rogue command | Backend interlock layer, device validation, ACLs |
| THR-20 link loss running actuators | Deadman timeout, safe stop |
| THR-21 E-stop bypass or auto-resume | Hardware power cut, no auto-resume, reset on site |
| THR-22 wrong voltage, short, overcurrent | 3.3V rule, fuses, ratings check, assembly checks |
| HZ-07 chemical exposure | No chemical hardware or logic |

## 8. Verification

Tests: ST-ESTOP-01..02, ST-FW-01..05, hardware test groups in FT-DOC-53 (Batch 7). Simulator-only checks can run at G-03/G-04; hardware checks need real parts at G-07. Status: NOT STARTED. Never mark a safety test passed without a recorded hardware test.

## 9. Open items

| Ref | Item |
|---|---|
| OQ-005 | Battery capacity and solar rating |
| OQ-006 | Motor stall and start current |
| OQ-007 | E-stop wiring method |
| FT-DOC-31, 32, 35 | Power budget, wiring plan, assembly plan (Batch 5) |
| SEC-323 | Secure boot, encryption and signing assessment |
