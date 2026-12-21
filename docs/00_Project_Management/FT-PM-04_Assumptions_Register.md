# FT-PM-04 – Assumptions and Open Questions Register

| Field | Value |
|---|---|
| Document ID | FT-PM-04 |
| Title | Assumptions and Open Questions Register |
| Version | 0.1.0 |
| Status | Draft – for review |
| Date | 2026-12-21 |
| Owner | Individual Developer (Project Owner) |
| Applies to | All FarmTwin planning and design |

## Revision history

| Version | Date | Author | Change |
|---|---|---|---|
| 0.1.0 | 2026-12-21 | Developer | Initial draft (Batch 1) |

## 1. Purpose

This register records statements that the plan takes as true without proof (**assumptions**) and facts that are not known yet (**open questions**). Each entry has a validation action. When an entry is checked, update its status and record the result.

## 2. Assumption register

| ID | Assumption | Basis | Impact if wrong | Validation action | Status |
|---|---|---|---|---|---|
| ASM-001 | The developer is a single person working part-time on the project. | Project brief | Schedule must grow. | Owner confirms capacity. | Approved baseline |
| ASM-002 | The laptop has 8 GB RAM and runs Windows. | Project brief | Local AI training could fail. | Check with `systeminfo` during PH-03 setup. | Approved baseline |
| ASM-003 | No hardware exists yet. All telemetry in early phases is simulated. | Project brief | Phase plan changes if hardware arrives early. | Owner confirms at each batch. | Approved baseline |
| ASM-004 | Simulated telemetry will use the same message schema as the planned ESP32 firmware. | Design intent | Dashboard code would need rework when hardware arrives. | FT-DOC-25 and FT-DOC-27 must define one shared schema; check in Batch 4. | Proposed design |
| ASM-005 | The project is for academic demonstration and possible hackathon entry. | Project brief | Scope and timeline change. | Owner confirms deadlines when known. | Approved baseline |
| ASM-006 | Input photos for AI will be clear, single-leaf or single-plant images close to the affected area. | General practice for this type of classifier | Model accuracy drops on real field photos. | Define capture guidance in FT-DOC-36; test with field photos in PH-14. | Assumption |
| ASM-007 | The demo site (campus or home) has Wi-Fi for the laptop, and hardware tests can use a phone hotspot later. | Common campus setting | Communication test plan changes. | Confirm site network in PH-08. | Assumption |
| ASM-008 | Public image datasets with suitable licences can be found for the seven crops. | General availability of open farm datasets | AI scope must be reduced or data must be collected. | Search and record licences in FT-DOC-37 (Batch 6). | To be verified |
| ASM-009 | The 12V battery and solar setup can power motors and pump together only with a verified power budget. | Hardware baseline | Current hardware list may need a larger battery or separate motor and pump supplies. | FT-DOC-31 power budget in Batch 5. | To be verified |
| ASM-010 | Soil pH sensors in the affordable range need regular calibration to be trusted. | Sensor behaviour in field use | pH readings and recommendations become unreliable. | FT-DOC-34 calibration plan and log. | Assumption |
| ASM-011 | The ESP32 DevKit V1 has enough GPIO for the baseline peripherals when shared buses and pin limits are counted. | Preliminary count | GPIO map needs an I/O expander or sensor removal. | Count pins in FT-DOC-30 (Batch 5). | To be verified |
| ASM-012 | AI models can run on the backend laptop within 8 GB RAM at demo time. | MobileNetV3-class models are small | Inference must be cloud-based or run at batch time. | Measure memory in PH-13. | To be verified |
| ASM-013 | Farmers will accept advice that shows confidence and may refuse to answer. | Responsible-AI design intent | User experience needs redesign. | User feedback during demo; no interviews done yet. | Assumption |
| ASM-014 | Fertilizer advice needs soil-test data, crop and growth stage; crop name alone is not enough. | Project brief | Advice quality is not acceptable. | Enforce in FT-DOC-42 and M21 acceptance criteria. | Approved baseline |
| ASM-015 | No internet connection is guaranteed at the demo site for AI or map tiles. | Common event condition | Leaflet map and cloud AI would fail. | Plan offline tile cache and local AI (DEC-009). | Assumption |

## 3. Open questions register

| ID | Question | Why it matters | Needed by | Status |
|---|---|---|---|---|
| OQ-001 | What are the academic deliverable dates (review, demo, submission)? | Sets the phase schedule. | FT-DOC-57 (Batch 8) | Open |
| OQ-002 | How is "growth stage" defined for each of the seven crops? | M21 fertilizer logic needs it. | Batch 2 / Batch 6 | Open |
| OQ-003 | Which soil-test parameters will be accepted (N-P-K, pH, EC, organic carbon)? | M21 input schema. | Batch 4 | Open |
| OQ-004 | Which regional agricultural source will be the verified source for pest and disease advice? | M22 advisory must be sourced, not generated. | Batch 6 | Open |
| OQ-005 | What battery chemistry, capacity and solar panel rating will be purchased? | Power budget and safety design. | Batch 5 | Open |
| OQ-006 | What are the stall and starting currents of the selected 12V geared motors? | BTS7960 driver sizing. | Batch 5 | Open |
| OQ-007 | Is a physical emergency stop a latching switch that cuts actuator power directly? | Safety requirement; must be fail-safe. | Batch 5 | Open |
| OQ-008 | Does the demo need multi-language labels (for example Marathi or Hindi)? | Farmer usability. | Batch 8 | Open |
| OQ-009 | Which pest classes are in scope for YOLOv8n detection? | Dataset and model plan. | Batch 6 | Open |
| OQ-010 | What is the licence of each dataset found? | Legal use in a hackathon or paper. | Batch 6 | Open |
| OQ-011 | How many users and roles are needed for the demo? | Auth design. | Batch 3 | Open |
| OQ-012 | Will GPS be tested outdoors only, and what accuracy is acceptable? | M07 acceptance criteria. | Batch 7 | Open |

## 4. Rules for this register

1. Add new entries at the next free number. Do not reuse numbers.
2. Change `Status` to `Validated – true`, `Validated – false` or `Closed` when checked. Add the date and evidence in the same row.
3. If an assumption proves false, check every document that cites it and raise a change.
4. Assumptions never count as evidence for an `Implemented` or `Tested` label.
