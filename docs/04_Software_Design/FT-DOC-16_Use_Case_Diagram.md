# FT-DOC-16 – UML Use Case Diagram

| Field | Value |
|---|---|
| Document ID | FT-DOC-16 |
| Title | UML Use Case Diagram |
| Version | 0.1.0 |
| Status | Draft – for review |
| Date | 2026-12-21 |
| Owner | Individual Developer (Project Owner) |
| Applies to | FarmTwin – Smart Agricultural Rover |

## Revision history

| Version | Date | Author | Change |
|---|---|---|---|
| 0.1.0 | 2026-12-21 | Developer | Initial draft (Batch 3) |

## 1. Purpose

This document lists the use cases of FarmTwin, the actors, and the links to functional requirements. Each use case has a fixed ID (`UC-nn`) for use in test plans and traceability.

## 2. Note on diagram form

Mermaid has no native UML use case shape. The diagram below uses a Mermaid flowchart with actor nodes and use case ovals/boxes inside a system boundary. The text tables are the authoritative source. The UML meaning is: actors outside the boundary, use cases inside, dashed arrows for «include» and «extend».

## 3. Actors

| Actor | Type | Description |
|---|---|---|
| Viewer | Human, read-only | Can view live data, Twin, map, history, AI results. |
| Operator | Human | Viewer, plus movement, pump, AI upload, fertilizer input, alert acknowledgement. |
| Administrator | Human | Operator, plus user, device and settings management. |
| Agronomy Advisor | Human | Uses AI views, advisory and review of results (role mapping per DEC-007). |
| Device | System actor | ESP32 firmware: sends telemetry, ACK and events; receives commands. |
| Simulator | System actor | Replaces the device for development and tests; same schema. |
| AI Service | System actor | Answers inference, fertilizer and advisory requests. |

Operator inherits Viewer. Administrator inherits Operator.

## 4. Use case diagram

```mermaid
flowchart LR
    VW["Actor: Viewer"]
    OP["Actor: Operator"]
    AD["Actor: Administrator"]
    AG["Actor: Agronomy Advisor"]
    DV["Actor: Device / Simulator"]
    AI["Actor: AI Service"]

    subgraph SYS["FarmTwin System Boundary"]
        UC01(["UC-01 Log in"])
        UC02(["UC-02 Manage users"])
        UC03(["UC-03 Manage devices"])
        UC04(["UC-04 View main dashboard"])
        UC05(["UC-05 View soil monitoring"])
        UC06(["UC-06 View environment monitoring"])
        UC07(["UC-07 Control rover movement"])
        UC08(["UC-08 View GPS map and track"])
        UC09(["UC-09 Configure irrigation"])
        UC10(["UC-10 Switch pump on or off"])
        UC11(["UC-11 View tank and flow"])
        UC12(["UC-12 View battery and solar"])
        UC13(["UC-13 View Digital Twin"])
        UC14(["UC-14 Screen crop disease from image"])
        UC15(["UC-15 Screen pest from image"])
        UC16(["UC-16 Screen nutrient deficiency"])
        UC17(["UC-17 Get fertilizer recommendation"])
        UC18(["UC-18 View pest and disease advisory"])
        UC19(["UC-19 Manage alerts"])
        UC20(["UC-20 View history and export data"])
        UC21(["UC-21 Configure settings"])
        UC22(["UC-22 View safety state and faults"])
        UC23(["UC-23 Run simulator test flow"])
    end

    VW --> UC01
    VW --> UC04
    VW --> UC05
    VW --> UC06
    VW --> UC08
    VW --> UC11
    VW --> UC12
    VW --> UC13
    VW --> UC20
    VW --> UC22
    OP --> UC07
    OP --> UC10
    OP --> UC14
    OP --> UC15
    OP --> UC16
    OP --> UC17
    OP --> UC18
    OP --> UC19
    AD --> UC02
    AD --> UC03
    AD --> UC09
    AD --> UC21
    AD --> UC23
    AG --> UC18
    AG --> UC14
    AG --> UC15
    AG --> UC16
    AG --> UC17
    DV --> UC04
    DV --> UC22
    AI --> UC14
    AI --> UC15
    AI --> UC16
    AI --> UC17
    AI --> UC18
    UC07 -. include .-> UC22
    UC10 -. include .-> UC22
    UC14 -. include .-> UC18
    UC15 -. include .-> UC18
    UC16 -. include .-> UC17
    UC19 -. extend .-> UC22
```

Figure FT-DOC-16-1: Use case diagram. Source: `diagrams/FT-DOC-16_Fig-1.mmd`.

## 5. Use case catalogue

| UC | Name | Primary actor | Module | FR items | Description |
|---|---|---|---|---|---|
| UC-01 | Log in | All human actors | M01 | FR-M01-01, FR-M01-03 | User enters name and password; receives a role-based session. |
| UC-02 | Manage users | Administrator | M01 | FR-M01-04 | Create, disable, change role. |
| UC-03 | Manage devices | Administrator | M02 | FR-M02-01..05 | Register device, view online state, edit, disable. |
| UC-04 | View main dashboard | Viewer | M03 | FR-M03-01..04 | Live overview with source labels and command state. |
| UC-05 | View soil monitoring | Viewer | M04 | FR-M04-02, FR-M04-03, FR-M04-05 | Latest values, chart, calibration, stale mark. |
| UC-06 | View environment monitoring | Viewer | M05 | FR-M05-02, FR-M05-03 | Temperature, humidity, rain state and events. |
| UC-07 | Control rover movement | Operator | M06 | FR-M06-01..06 | Direction and stop commands; state from server. |
| UC-08 | View GPS map and track | Viewer | M07 | FR-M07-02, FR-M07-03, FR-M07-05 | Leaflet map, accuracy circle, track, measured label. |
| UC-09 | Configure irrigation | Administrator | M08, M16 | FR-M08-04, FR-M16-03 | Mode and limits per device. |
| UC-10 | Switch pump on or off | Operator | M08 | FR-M08-02, FR-M08-03, FR-M08-05 | Manual control; blocked by interlocks; max run time. |
| UC-11 | View tank and flow | Viewer | M09 | FR-M09-05 | Tank percentage, flow rate, pump state. |
| UC-12 | View battery and solar | Viewer | M10 | FR-M10-02 | Battery level, charging, solar status, chart. |
| UC-13 | View Digital Twin | Viewer | M11 | FR-M11-01..06 | Live 3D rover state with labels. |
| UC-14 | Screen crop disease from image | Operator | M19 | FR-M19-01..06 | Upload image; class, confidence or abstain; no diagnosis claim. |
| UC-15 | Screen pest from image | Operator | M20 | FR-M20-01..06 | Detections, risk level, confidence or unable to assess. |
| UC-16 | Screen nutrient deficiency | Operator | M21 | FR-M21-01 | Deficiency class, confidence or abstain. |
| UC-17 | Get fertilizer recommendation | Operator | M21 | FR-M21-02..06 | Needs crop, growth stage and soil fields; rejects crop-only input. |
| UC-18 | View advisory | Viewer | M22 | FR-M22-01..06 | Sourced entries only; warning on chemical content. |
| UC-19 | Manage alerts | Operator | M13 | FR-M13-03..06 | View, acknowledge, clear; cooldown prevents repeats. |
| UC-20 | View history and export | Viewer | M14, M15 | FR-M14-01..05, FR-M15-01..04 | Range queries, summaries, CSV export with source labels. |
| UC-21 | Configure settings | Administrator | M16 | FR-M16-01..05 | Thresholds, crop profiles, irrigation limits, change log. |
| UC-22 | View safety state and faults | Viewer / Device | M17 | FR-M17-01..06 | E-stop state, faults, safety event log. |
| UC-23 | Run simulator test flow | Administrator | M18 | FR-M18-01..04 | Start simulator, inject faults, see end-to-end flow. |

## 6. Detailed use cases (key flows)

### UC-07 Control rover movement

| Field | Content |
|---|---|
| Actor | Operator |
| Precondition | User logged in; device registered and online; role is Operator or Administrator. |
| Main flow | 1. Operator selects direction. 2. System checks role, active command and interlocks. 3. System publishes command, shows sent. 4. Device checks interlocks and expiry. 5. Device moves and sends ACK. 6. System shows acknowledged. 7. Device sends obstacle or timeout event if stopped. |
| Alternates | Interlock fails → state `stopped_safety` with reason. No ACK in time → state `failed`, stop command published. E-stop active → control disabled. |
| Postcondition | Command record stored; Digital Twin shows movement state. |
| FR | FR-M06-01..06, FR-M17-02, FR-M17-04, FR-M17-05 |

### UC-14 Screen crop disease from image

| Field | Content |
|---|---|
| Actor | Operator |
| Precondition | User logged in; AI service up. |
| Main flow | 1. Operator uploads image. 2. System checks file type and size. 3. AI returns class and confidence. 4. System stores result with model version. 5. Screen shows result, confidence and limitation text. |
| Alternates | Low confidence, unsupported crop or bad image → abstain with reason. AI service down → 503 message, no result stored. |
| Postcondition | Result stored; advisory link offered where a verified entry exists. |
| FR | FR-M19-01..06, FR-M22-01..04 |

### UC-17 Get fertilizer recommendation

| Field | Content |
|---|---|
| Actor | Operator |
| Precondition | User logged in; crop profile exists. |
| Main flow | 1. Operator selects crop and growth stage and enters soil test values. 2. System validates required fields. 3. Rule engine returns recommendation with inputs, units, rule version and reasoning. 4. System stores and shows result with limitation text. |
| Alternates | Missing soil or growth-stage fields → rejected with the missing field list. Crop name only → rejected. |
| Postcondition | Recommendation stored with inputs and rule version. |
| FR | FR-M21-02..06 |

### UC-22 View safety state and faults

| Field | Content |
|---|---|
| Actor | Viewer, Operator, Device |
| Precondition | Device online or last state known. |
| Main flow | 1. Device reports E-stop, fault or safety events. 2. System records, raises alert, updates dashboard and Twin. 3. Operator sees state. |
| Alternates | E-stop active → movement and pump controls disabled; no auto-resume. |
| Postcondition | Safety log row stored; alert open. |
| FR | FR-M17-01..06, FR-M13-02 |

## 7. Traceability

| Actor | Use cases |
|---|---|
| Viewer | UC-01, UC-04, UC-05, UC-06, UC-08, UC-11, UC-12, UC-13, UC-18, UC-20, UC-22 |
| Operator | UC-07, UC-10, UC-14..UC-19 |
| Administrator | UC-02, UC-03, UC-09, UC-21, UC-23 |
| Agronomy Advisor | UC-14..UC-18 |
| Device | UC-04 (state source), UC-22 |
| AI Service | UC-14..UC-18 |

## 8. Open items

| Ref | Item |
|---|---|
| DEC-007 | Final role model; Advisor role is proposed |
| OQ-008 | Language of interface labels |
