# FT-DOC-08 – Scope Exclusions and Assumptions

| Field | Value |
|---|---|
| Document ID | FT-DOC-08 |
| Title | Scope Exclusions and Assumptions |
| Version | 0.2.0 |
| Status | Draft – for review |
| Date | 2026-12-21 |
| Owner | Individual Developer (Project Owner) |
| Applies to | FarmTwin – Smart Agricultural Rover |

## Revision history

| Version | Date | Author | Change |
|---|---|---|---|
| 0.1.0 | 2026-12-21 | Developer | Initial draft (Batch 2) |
| 0.2.0 | 2026-12-21 | Developer | Recorded ADR-001: frontend is Next.js, React, TypeScript, CSS |

## 1. Purpose

This document fixes the scope boundary: what FarmTwin does **not** do (exclusions), what is deferred, which ambiguous items are clearly in or out, and which assumptions the scope depends on. FR items are in FT-DOC-07. Assumption detail is in FT-PM-04.

## 2. Scope rule

A feature is in scope only if it appears in FT-DOC-03 (In scope) or FT-DOC-07 (FR/NFR). Anything not listed there is out of scope until the project owner approves a change under FT-PM-02, Section 12.

## 3. Exclusions

| ID | Excluded item | Reason | Consequence / alternative | Label |
|---|---|---|---|---|
| EXC-01 | Automatic chemical mixing, spraying or injection | Safety rule: no automatic chemical spraying | Advisory is text only; chemical use needs human action and product-label compliance | Approved baseline |
| EXC-02 | Autonomous navigation and path planning | Not needed to meet the objectives; high complexity for one developer | Rover is driven by operator commands with obstacle stop and timeout stop | Approved baseline |
| EXC-03 | Precise wheel odometry and absolute position estimation | No validated wheel encoders or position algorithm | Movement state comes from commands and ACK; position comes from GPS with accuracy shown | Approved baseline |
| EXC-04 | Multi-rover fleet management | One rover in scope | Database uses a device ID, so more devices can be added later without scope change | Approved baseline |
| EXC-05 | Native mobile or desktop apps | Approved stack is responsive web only | Dashboard is a responsive web app built with Next.js, React, TypeScript and CSS (ADR-001) | Approved baseline |
| EXC-06 | Yield, market price or finance prediction | Outside the project goal | None | Approved baseline |
| EXC-07 | Cloud hosting as a requirement, multi-tenant SaaS | Local-first design on 8 GB laptop | DEC-003, DEC-009; cloud is optional only | Pending decision |
| EXC-08 | Live video streaming from the rover | Not in the approved hardware list; bandwidth and power cost | Sensor telemetry and photos only | Approved baseline |
| EXC-09 | AI model training on the local laptop | 8 GB RAM limit | Training on Google Colab (PH-12) | Approved baseline |
| EXC-10 | Confirmed agronomic diagnosis or laboratory soil testing | AI is a screening aid | Output shows confidence, abstain and limitation text | Approved baseline |
| EXC-11 | RTK or centimetre-level GPS precision | NEO-6M is a standard GPS module | Show GPS accuracy; no precision claim | Approved baseline |
| EXC-12 | Voice control and regional-language UI | Not requested for the first version | OQ-008; English labels first | Proposed design |
| EXC-13 | Remote over-the-air (OTA) firmware updates | Not in the approved firmware scope | Firmware update by cable during development | Proposed design |
| EXC-14 | Water-quality measurement, water treatment or fertilizer injection | Not in scope | Water tank holds clean water only | Proposed design |
| EXC-15 | Weather forecast integration | Not in the approved stack | Uses local sensors only | Proposed design |
| EXC-16 | Automatic resume after emergency stop | Safety rule | On-site reset needed | Approved baseline |
| EXC-17 | Additional crops beyond the seven approved | Approved baseline scope | Crop profiles limited to the seven | Approved baseline |

## 4. Deferred items

These items are not in the first delivery. They can be considered after PH-14, with owner approval.

| ID | Deferred item | Reason for deferral | When it could return |
|---|---|---|---|
| DEF-01 | Regional-language interface (Marathi, Hindi) | Not requested yet | After OQ-008 is answered |
| DEF-02 | More crops beyond the seven | Dataset and knowledge base work | After PH-14 |
| DEF-03 | PDF summary report (FR-M15-03, Could) | Lowest priority | If time remains in PH-10 |
| DEF-04 | Cloud deployment and remote access | Local-first plan | Only if local demo limits appear |
| DEF-05 | Larger rover, more sensors, camera module for live images | Hardware not purchased | After hardware validation |
| DEF-06 | Pest and disease advisory for chemical treatment plans | Needs verified source and legal review | After OQ-004 and FT-DOC-42 |
| DEF-07 | Wind or light sensors | Not in approved hardware list | After FT-DOC-28 review |
| DEF-08 | Wheel encoders for odometry | Not in approved hardware list | Only with a new hardware approval |

## 5. In/out clarifications

Some topics can be read two ways. This table fixes the reading.

| Topic | Decision | Label |
|---|---|---|
| Fertilizer recommendation | **In scope** as structured advice from soil test data, crop and growth stage. Crop name alone is rejected. | Approved baseline |
| Pesticide recommendation | **Out of scope** as a dose or product prescription from image input. Advisory text from verified sources is in scope, with warnings. | Approved baseline |
| Crop identification from image | **In scope, limited**: M19 may return a crop label from the seven approved crops with confidence or abstain. It is not a general crop identifier. | Proposed design |
| Pest detection | **In scope as screening**: detections and risk level with confidence; no detection is never shown as "no pest". | Approved baseline |
| Rover autonomy | **Out**: no self-driving; remote operator commands only. | Approved baseline |
| Obstacle handling | **In scope as stop only**: the rover stops; it does not steer around an obstacle by itself. | Approved baseline |
| Manual pump control | **In scope** with interlocks and maximum run time. | Approved baseline |
| Irrigation fluid | **Clean water only**; no fertilizer or chemical in the tank. | Approved baseline |
| Map display | **In scope** with Leaflet; needs cached tiles for offline demo (NFR-REL-06). | Proposed design |
| Digital Twin accuracy | **In scope as state mirror**: the Twin shows reported state and labels its source. It does not measure the field. | Approved baseline |
| Hardware testing | **In scope** at PH-13–PH-14, only after purchase and assembly. | Approved baseline |
| Accounts | **Local accounts only**; no social login, no email service. | Proposed design |

## 6. Assumptions the scope depends on

The full register is FT-PM-04. These assumptions have direct scope impact:

| ASM | Assumption | Scope impact if false |
|---|---|---|
| ASM-002 | 8 GB Windows laptop | Local tools and inference may not run; more moves to Colab or a smaller local model |
| ASM-003 | No hardware yet | Simulation stays the test source until PH-13 |
| ASM-004 | Simulator and firmware share one schema | Dashboard and backend rework when hardware arrives |
| ASM-007 | Site Wi-Fi or hotspot available | Communication test plan and demo plan change |
| ASM-008 | Licensed datasets exist for seven crops | AI scope reduced to crops with data, or data collected |
| ASM-009 | 12V battery and solar can meet the power budget | Hardware list changes; motors and pump may need separate supply |
| ASM-011 | ESP32 pins fit the peripherals | I/O expander or sensor removal needed |
| ASM-012 | Local AI inference fits 8 GB | AI moves to batch or cloud (DEC-009) |
| ASM-015 | No internet guaranteed at demo | Offline demo plan needed (NFR-REL-06) |

## 7. External constraints and dependencies

| ID | Constraint / dependency | Effect | Handling |
|---|---|---|---|
| CON-01 | One developer | One phase at a time; no parallel workstreams | Phase order; cut optional features first |
| CON-02 | Academic deadlines not set (OQ-001) | No dated plan | Phase plan by order; dates added when known |
| CON-03 | Google Colab availability and session limits | Training runs may be interrupted | Save checkpoints and model versions to storage |
| CON-04 | Dataset licences (OQ-010) | Only licensed data can be used | Record source and licence before use (FT-DOC-37) |
| CON-05 | Local pesticide and fertilizer regulations | Advisory must respect local rules | Warning text; human verification; no dose from image |
| CON-06 | Hardware delivery time and quality | PH-13 depends on it | Buy after PH-09 end-to-end simulation (DEC-010) |
| CON-07 | Browser WebGL support | Digital Twin needs WebGL | Check browser in PH-09 |
| CON-08 | Clean water supply for tests | Pump tests need water | Test plan uses clean water only |

## 8. Scope change control

1. Any new feature request goes to the project owner and gets an ID before work starts.
2. The owner approves or rejects it. An approval updates FT-DOC-03, FT-DOC-07 and this document in the same change.
3. No new product module is created without approval (approved baseline rule).
4. Deferred items stay in Section 4 until the owner approves a return.

## 9. Scope acceptance checklist

| Check | Result |
|---|---|
| Every exclusion has a reason and a consequence | Yes |
| Every ambiguous topic has one fixed reading | Yes |
| Scope assumptions link to FT-PM-04 | Yes |
| Exclusions do not contradict FT-DOC-07 | Checked: no FR asks for an excluded item |
| New modules added | None |
| FR or NFR marked Implemented or Tested | None |
