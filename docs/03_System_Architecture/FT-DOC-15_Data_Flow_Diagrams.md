# FT-DOC-15 – Data Flow Diagrams

| Field | Value |
|---|---|
| Document ID | FT-DOC-15 |
| Title | Data Flow Diagrams |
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

This document shows the data flow for FarmTwin: external entities, processes, data stores and the data that moves between them. Each diagram uses the standard data-flow shapes in Mermaid flowchart form. Numbers and names match FT-DOC-09 (components) and FT-DOC-11 (services). Process and store numbering is fixed here for later batches.

## 2. Level 0 – Context diagram

```mermaid
flowchart LR
    OP["Operator / Administrator"] -->|login, commands, settings, images, soil test input| FT["0. FarmTwin System"]
    FT -->|live state, alerts, AI results, advisory, reports| OP
    DEV["Rover Firmware (ESP32)"] -->|telemetry, status, ACK, safety events| FT
    FT -->|commands| DEV
    SIM["Simulator"] -->|simulated telemetry, ACK, injected faults| FT
    FT -->|commands| SIM
    AI["AI Service"] -->|classes, detections, confidence, abstain, recommendations| FT
    FT -->|images, structured input| AI
```

Figure FT-DOC-15-1: Level 0 context diagram. Source: `diagrams/FT-DOC-15_Fig-1.mmd`.

## 3. Data stores

| ID | Store | Key data | Written by | Read by |
|---|---|---|---|---|
| D1 | Devices | Device ID, name, type, secret hash/record, enabled flag | P2 | P4, P5, P9 |
| D2 | Users | Username, password hash, role | P1 | P1 |
| D3 | Telemetry | Sensor values, device ID, UTC time, source, schema version | P3 | P7, P9, P5 |
| D4 | Commands | Command ID, type, params, state, timestamps | P4 | P4, P7, P9 |
| D5 | Alerts | Type, severity, device ID, state, timestamps | P6 | P7, P9 |
| D6 | Settings | Thresholds, irrigation limits, timeouts, crop profiles | P10 | P3, P4, P5, P6 |
| D7 | AI results | Task, image reference, output, confidence, abstain, model version | P8 | P7, P9 |
| D8 | Advisory KB | Crop, issue, advice text, source citation, verification status | Offline curation | P8 (read only) |
| D9 | Safety log | Event type, device ID, time, details | P6 / P4 | P7 |

## 4. Level 1 – Main processes

```mermaid
flowchart LR
    OP["Operator / Admin"] -->|credentials| P1["P1 Authenticate and authorize"]
    P1 <--> D2[("D2 Users")]
    OP -->|device setup, settings| P2["P2 Manage devices and settings"]
    P2 <--> D1[("D1 Devices")]
    P2 <--> D6[("D6 Settings")]
    DEV["Device / Simulator"] -->|telemetry| P3["P3 Ingest telemetry"]
    P3 -->|valid record| D3[("D3 Telemetry")]
    P3 -->|snapshot| P9["P9 Live state and broadcast"]
    P3 -->|values| P5["P5 Irrigation rules"]
    P3 -->|values| P6["P6 Alert engine"]
    P5 -->|pump request| P4["P4 Command and safety"]
    OP -->|move or pump command| P4
    P4 -->|interlock data| D6
    P4 -->|command, state| D4[("D4 Commands")]
    P4 -->|MQTT command| DEV
    DEV -->|ACK, safety events| P4
    P6 -->|alert| D5[("D5 Alerts")]
    P6 -->|safety event| D9[("D9 Safety log")]
    OP -->|image, soil test input| P8["P8 AI processing"]
    P8 <-->|request, result| AI["AI service"]
    AI -->|reads| D8[("D8 Advisory KB")]
    P8 -->|result| D7[("D7 AI results")]
    P8 -->|result event| P9
    P9 -->|WebSocket events| OP
    OP -->|history, export request| P7["P7 History and reports"]
    P7 -->|query| D3
    P7 -->|query| D4
    P7 -->|query| D5
    P7 -->|query| D7
    P7 -->|file| OP
```

Figure FT-DOC-15-2: Level 1 data flow. Source: `diagrams/FT-DOC-15_Fig-2.mmd`.

| Process | Name | Components | Modules |
|---|---|---|---|
| P1 | Authenticate and authorize | C-AUTH, C-API | M01 |
| P2 | Manage devices and settings | C-API, C-DB | M02, M16 |
| P3 | Ingest telemetry | C-MQTT, C-INGEST | M04, M05, M07, M09, M10, M12 |
| P4 | Command and safety | C-CMD, C-SAFE | M06, M08, M17 |
| P5 | Irrigation rules | C-IRR | M08, M09 |
| P6 | Alert engine | C-ALERT | M13, M17 |
| P7 | History and reports | C-API, C-DB | M14, M15 |
| P8 | AI processing | C-AIREST, C-AISERV, C-FERT, C-KB | M19, M20, M21, M22 |
| P9 | Live state and broadcast | C-STATE, C-WS | M03, M11 |

## 5. Level 2 – P3 Ingest telemetry

```mermaid
flowchart LR
    IN["Telemetry message"] --> V1{"Schema version and required fields valid?"}
    V1 -->|no| RJ["Reject, log, count error"]
    V1 -->|yes| V2{"Duplicate msg_id?"}
    V2 -->|yes| IG["Ignore duplicate"]
    V2 -->|no| V3{"Values in physical range?"}
    V3 -->|no| FL["Flag and reject invalid field, log"]
    V3 -->|yes| SV["Store in D3 with source label and UTC time"]
    SV --> SN["Update C-STATE snapshot"]
    SN --> EV["Emit: telemetry.update"]
    SN --> AL["Call P6 alert engine"]
    SN --> IR["Call P5 irrigation rules if auto mode"]
```

Figure FT-DOC-15-3: P3 telemetry ingest. Source: `diagrams/FT-DOC-15_Fig-3.mmd`.

Rules: the `source` field is kept from the sender. The store keeps the device timestamp and the server receive time (FT-DOC-27).

## 6. Level 2 – P4 Command and safety

```mermaid
flowchart LR
    REQ["Command request (user or P5)"] --> AU{"User role allowed?"}
    AU -->|no| R1["403 refuse, log"]
    AU -->|yes| L1{"One active movement command?"}
    L1 -->|no| R2["Reject: command in progress"]
    L1 -->|yes| IL{"Interlocks pass? E-stop, online, battery, obstacle, tank, timeout"}
    IL -->|no| R3["State = stopped_safety, reason"]
    IL -->|yes| PB["Publish MQTT cmd, state = sent"]
    PB --> WT["Wait for ACK until timeout"]
    WT -->|ACK accepted or executed| OK["State = acknowledged"]
    WT -->|ACK rejected| RC["State = rejected, reason"]
    WT -->|no ACK before timeout| TO["State = failed, publish stop cmd"]
    TO --> SL["Write to D9 safety log if needed"]
```

Figure FT-DOC-15-4: P4 command and safety. Source: `diagrams/FT-DOC-15_Fig-4.mmd`.

## 7. Level 2 – P5 Irrigation rules

```mermaid
flowchart LR
    T["New soil moisture + tank + mode"] --> M{"Mode = auto?"}
    M -->|no| N1["No automatic action"]
    M -->|yes| ES{"E-stop active?"}
    ES -->|yes| N2["Do not act, no auto-resume"]
    ES -->|no| PU{"Pump currently on?"}
    PU -->|no| S1{"Moisture below start threshold and tank above minimum?"}
    S1 -->|yes| ON["Request pump on via P4, log event"]
    S1 -->|no| N3["Stay off"]
    PU -->|yes| S2{"Moisture at or above stop threshold, or max run time reached, or tank low?"}
    S2 -->|yes| OFF["Request pump off via P4, record volume and time"]
    S2 -->|no| N4["Keep pumping"]
```

Figure FT-DOC-15-5: P5 irrigation rules. Source: `diagrams/FT-DOC-15_Fig-5.mmd`.

## 8. Level 2 – P8 AI processing

```mermaid
flowchart LR
    IN["Image and/or structured input"] --> CK{"File type, size, task valid?"}
    CK -->|no| R["Return 4xx, no result stored"]
    CK -->|yes| T{"Task type"}
    T -->|disease, pest, deficiency| MD["Load model by name and version"]
    MD --> PR["Predict with confidence"]
    PR --> AB{"Confidence at or above threshold and input supported?"}
    AB -->|no| ABS["Return abstain with reason"]
    AB -->|yes| RES["Return class or detections with confidence"]
    T -->|fertilizer| FV{"Crop, growth stage and required soil fields present?"}
    FV -->|no| REJ["Reject, list missing fields"]
    FV -->|yes| FR["Apply rule set, return inputs, rule version, reasoning"]
    T -->|advisory| KB["Lookup D8 by crop and issue"]
    KB --> KF{"Verified entry exists?"}
    KF -->|no| NA["Return: verified guidance not available"]
    KF -->|yes| KOUT["Return entry with source citation and verification status"]
    RES --> SV["Store in D7 with model version"]
    ABS --> SV
    FR --> SV
    KOUT --> SV
    SV --> EV["Emit ai.result event"]
```

Figure FT-DOC-15-6: P8 AI processing. Source: `diagrams/FT-DOC-15_Fig-6.mmd`.

## 9. Data flow rules

| ID | Rule | Requirement |
|---|---|---|
| DF-01 | Every HTTP request carries an authenticated user except login and health. | FR-M01-03, NFR-SEC-03 |
| DF-02 | The device or simulator is the only source of telemetry values. The backend never edits a measured value. | AP-03 |
| DF-03 | Every stored telemetry row carries source (measured/simulated) and schema version. | FR-M04-01, NFR-DATA-01 |
| DF-04 | A command state changes only on publish, ACK, timeout or safety stop. | FR-M06-06, FR-M12-06 |
| DF-05 | Safety events write to D9 and raise alerts in D5. | FR-M13-02, FR-M17-06 |
| DF-06 | AI results are stored only with model version, confidence and abstain flag. | FR-M19-04, NFR-DATA-04 |
| DF-07 | Advisory output comes only from D8. No free generation. | FR-M22-04 |
| DF-08 | Live updates to the browser go only through C-WS from C-STATE or services. | FR-M12-07 |
| DF-09 | Exports include the source label and UTC timestamps. | FR-M15-04 |

## 10. Traceability

| Process | FR items |
|---|---|
| P1 | FR-M01-01..05 |
| P2 | FR-M02-01..05, FR-M16-01..05 |
| P3 | FR-M04-01, FR-M05-01, FR-M05-04, FR-M07-01, FR-M07-04, FR-M09-01, FR-M10-01, FR-M10-05, FR-M12-01..05 |
| P4 | FR-M06-01..06, FR-M08-02, FR-M08-03, FR-M08-06, FR-M17-01..06 |
| P5 | FR-M08-01, FR-M08-04, FR-M08-05, FR-M09-02, FR-M09-03 |
| P6 | FR-M13-01..06, FR-M05-05, FR-M10-03 |
| P7 | FR-M14-01..05, FR-M15-01..04 |
| P8 | FR-M19-01..06, FR-M20-01..06, FR-M21-01..06, FR-M22-01..06 |
| P9 | FR-M03-01..05, FR-M11-01..06, FR-M12-07 |
