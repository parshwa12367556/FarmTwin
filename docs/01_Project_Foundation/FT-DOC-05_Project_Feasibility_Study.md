# FT-DOC-05 – Project Feasibility Study

| Field | Value |
|---|---|
| Document ID | FT-DOC-05 |
| Title | Project Feasibility Study |
| Version | 0.2.0 |
| Status | Draft – for review |
| Date | 2026-12-21 |
| Owner | Individual Developer (Project Owner) |
| Applies to | FarmTwin – Smart Agricultural Rover |

## Revision history

| Version | Date | Author | Change |
|---|---|---|---|
| 0.1.0 | 2026-12-21 | Developer | Initial draft (Batch 1) |
| 0.2.0 | 2026-12-21 | Developer | Recorded ADR-001 stack: Next.js, React, TypeScript, CSS; SQLite only |

## 1. Purpose

This study checks whether FarmTwin can be built with the given limits: one developer, an 8 GB Windows laptop, no hardware yet and a software-first plan. Each feasibility area states what is known, what is uncertain and how the uncertainty is handled. No cost figures, timings or performance numbers are stated until they are measured.

## 2. Technical feasibility

| Check | Status | Evidence or reasoning | Action |
|---|---|---|---|
| Stack is suitable for the goal | Feasible | FastAPI, SQLAlchemy, SQLite, MQTT, Next.js, React, TypeScript, CSS, Chart.js, Three.js and Leaflet are approved and well documented. | None |
| Runs on 8 GB RAM | Likely feasible | Python backend, Mosquitto, SQLite and a browser fit in memory for one developer. AI training is on Colab. Inference memory is not measured. | Measure in PH-13 (ASM-012) |
| Heavy AI training | Feasible | Colab is approved for training. No local training required. | None |
| Telemetry before hardware | Feasible | A Python MQTT simulator with the firmware message schema is proposed. | Approve DEC-005 |
| One developer can deliver 22 modules | Risk | Broad scope. Phases are ordered so each adds a testable piece. | Scope control; see RSK register (FT-DOC-61) |
| ESP32 has enough I/O | To be verified | 8+ peripheral functions on one ESP32 need a pin count. | FT-DOC-30 in Batch 5 |
| Motor driver sizing | To be verified | BTS7960 must handle combined starting and stall current of two motors per driver. No motor is selected. | FT-DOC-29, FT-DOC-31 |
| Power budget | To be verified | Battery, solar and pump loads are not yet sized. | FT-DOC-31 |
| Sensor accuracy | To be verified | Low-cost moisture and pH sensors need calibration. | FT-DOC-34 |
| AI dataset availability | Uncertain | Suitable licensed datasets for seven crops may be limited. | Search in Batch 6 (ASM-008) |
| AI inference on laptop | Uncertain | A MobileNetV3-class model is small, but memory is not measured. | PH-13 test |
| Digital Twin performance | Likely feasible | A simple Three.js rover model with low polygon count fits a normal browser. No measurement yet. | PH-09 check |

## 3. Economic feasibility

- **Software:** all approved tools and libraries are open source and free to use.
- **Hardware:** the baseline list is defined, but the buyer must compare actual prices. This study gives no prices.
- **Cost control:** the purchase is proposed to happen after the simulated end-to-end flow works (DEC-010). This avoids buying parts for a design that later changes.
- **Cost template:** FT-DOC-62 (Batch 8) holds the cost structure. It stays blank until quotes exist.
- **Savings claim:** water and input savings are possible benefits, but no saving figure is claimed without measurement.

Status: **Likely feasible, pending component quotes and power budget.**

## 4. Operational feasibility

| Aspect | Finding | Action |
|---|---|---|
| Who uses the dashboard | One trained operator can use the web dashboard. | User manual FT-DOC-67 |
| Farmer effort | Low: the rover moves to the crop row and the dashboard shows state. | Demo test with a first-time user |
| Training need | Basic: start, stop, check alerts, upload a photo. | Short demo script in FT-DOC-65 |
| Safety for users | Motors and pump must be physically stoppable. | E-stop design, FT-DOC-31 |
| Soil handling | Probes must enter soil only at the chosen point. | Assembly plan FT-DOC-35 |
| Network need | Wi-Fi between laptop and rover. No internet guaranteed at demo. | Offline plan (ASM-015) |
| Language | English first. Regional language labels are an open question. | OQ-008 |

Status: **Feasible with basic training.**

## 5. Schedule feasibility

- The 14 approved phases give an order and dependencies.
- No calendar dates are set, because academic deadlines are not yet known (OQ-001).
- One developer means phases run one at a time.
- The biggest schedule risks are AI dataset work (PH-11) and hardware bring-up (PH-13), where issues can appear late.

Status: **Feasible in principle. Dates pending OQ-001.**

## 6. Legal, safety and ethical feasibility

| Area | Requirement | Handling | Status |
|---|---|---|---|
| Dataset licences | Use only data with a clear licence that allows academic use. | FT-DOC-37 records source and licence per dataset. | To be verified |
| Agronomic advice | Advice must come from verified sources. | FT-DOC-42 knowledge base; M22 cites sources. | Proposed design |
| Chemical safety | No image-based pesticide dose; no automatic spraying. | Rules in FT-DOC-43; human verification required. | Approved baseline |
| Electrical safety | Fuses, disconnect, E-stop, 3.3V logic limits for ESP32. | FT-DOC-31, FT-DOC-32. | Proposed design |
| Irrigation safety | Clean water for initial tests; dry-run and timeout protection. | FT-DOC-31, M09 interlocks. | Approved baseline |
| Medical or chemical claims | No diagnosis claims. | Limitation text in every AI output. | Approved baseline |
| Privacy | Minimal personal data; no image of people required. | FT-DOC-48 in Batch 7. | Proposed design |
| GPS data | Location stored for the device. | Local storage only for the project. | Proposed design |

## 7. Risk summary

High-level risks found in this study. Detailed scoring is in FT-DOC-61 (Batch 8).

| Risk | Effect | Early action |
|---|---|---|
| Dataset gaps for seven crops | AI workstreams weak or limited in scope | Start dataset search in PH-11 early; allow reduced class scope |
| Hardware arrives late or faulty | PH-13 slips | Build and test full flow on simulator; buy after PH-09 (DEC-010) |
| Motor current exceeds plan | Driver or battery undersized | Measure motor stall current before purchase |
| Power budget not met | Rover stops or resets | Size battery and solar after measurement |
| Scope too wide for one developer | Incomplete delivery | Phase order; cut optional features first |
| Sensor calibration drift | Wrong readings and alerts | Calibration plan and log |

## 8. Feasibility verdict

FarmTwin is **technically and operationally feasible** with the approved stack, within the 8 GB laptop and one-developer limits, if the software-first approach is kept and the hardware and AI unknowns are checked before the related phase starts. Unknown items that block approval:

| Ref | Unknown |
|---|---|
| DEC-005 | Telemetry simulator approach |
| ASM-008 / OQ-010 | Dataset availability and licences |
| OQ-005, OQ-006 | Battery and motor ratings |
| OQ-001 | Deadlines |
| ASM-012 | AI memory on laptop |
