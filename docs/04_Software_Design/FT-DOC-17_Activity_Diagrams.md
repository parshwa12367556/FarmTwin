# FT-DOC-17 – UML Activity Diagrams

| Field | Value |
|---|---|
| Document ID | FT-DOC-17 |
| Title | UML Activity Diagrams |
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

This document shows the main activity flows of FarmTwin as flowcharts with start, decision and end nodes. Activity IDs (`ACT-nn`) are fixed for traceability. Each flow matches the requirements in FT-DOC-07 and the data flows in FT-DOC-15.

## 2. ACT-01 – Login and role gate

```mermaid
flowchart TD
    S(["Start"]) --> IN["User enters username and password"]
    IN --> CHK{"Credentials valid and account enabled?"}
    CHK -->|no| FAIL["Show error, count failed attempt"]
    FAIL --> LOCK{"Attempt limit reached?"}
    LOCK -->|yes| LOCKED["Lock for a short period, log event"]
    LOCK -->|no| IN
    LOCKED --> E(["End"])
    CHK -->|yes| TOK["Issue access token with role"]
    TOK --> MENU["Open dashboard with role-based menu"]
    MENU --> E
```

Figure FT-DOC-17-1: ACT-01 login. Source: `diagrams/FT-DOC-17_Fig-1.mmd`. FR: FR-M01-01..05.

## 3. ACT-02 – Telemetry ingest

```mermaid
flowchart TD
    S(["Device or simulator publishes telemetry"]) --> V{"Schema version and required fields valid?"}
    V -->|no| RJ["Reject, log, no store"]
    V -->|yes| D{"Duplicate msg_id?"}
    D -->|yes| IGN["Ignore"]
    D -->|no| R{"Values in physical range?"}
    R -->|no| FL["Reject field, log"]
    R -->|yes| ST["Store record with source, UTC time, schema version"]
    ST --> SN["Update live state snapshot"]
    SN --> WS["Broadcast telemetry.update"]
    SN --> AL["Run alert rules"]
    SN --> IR{"Device irrigation mode = auto?"}
    IR -->|yes| RULE["Run irrigation rules ACT-04"]
    IR -->|no| E(["End"])
    AL --> E
    WS --> E
    RJ --> E
    IGN --> E
    FL --> E
    RULE --> E
```

Figure FT-DOC-17-2: ACT-02 telemetry ingest. Source: `diagrams/FT-DOC-17_Fig-2.mmd`. FR: FR-M04-01, FR-M05-01, FR-M05-04, FR-M12-01..05.

## 4. ACT-03 – Movement command with safety checks

```mermaid
flowchart TD
    S(["Operator selects direction"]) --> ROLE{"Role allowed?"}
    ROLE -->|no| R1["403 refuse"]
    ROLE -->|yes| ACT{"Active movement command pending?"}
    ACT -->|yes| R2["Reject: command in progress"]
    ACT -->|no| IL{"Interlocks pass? E-stop off, device online, battery ok, no obstacle, not low power"}
    IL -->|no| R3["Reject with reason, state = stopped_safety"]
    IL -->|yes| PB["Create command ID, publish MQTT cmd, state = sent"]
    PB --> WS1["Show sent"]
    WS1 --> WAIT{"ACK before timeout?"}
    WAIT -->|executed or accepted| ACK["State = acknowledged, show acknowledged"]
    WAIT -->|rejected| REJ["State = rejected with reason"]
    WAIT -->|timeout| TO["State = failed, publish stop command"]
    TO --> AL["Raise alert if configured"]
    ACK --> E(["End"])
    REJ --> E
    R1 --> E
    R2 --> E
    R3 --> E
    AL --> E
```

Figure FT-DOC-17-3: ACT-03 movement command. Source: `diagrams/FT-DOC-17_Fig-3.mmd`. FR: FR-M06-01..06, FR-M17-02, FR-M17-04.

## 5. ACT-04 – Automatic irrigation cycle

```mermaid
flowchart TD
    S(["Telemetry update in auto mode"]) --> ES{"E-stop active?"}
    ES -->|yes| NA["No action, no auto-resume"]
    ES -->|no| PU{"Pump reported on?"}
    PU -->|no| TRIG{"Moisture below start threshold?"}
    TRIG -->|no| NO["Stay off"]
    TRIG -->|yes| TANK{"Tank above minimum level?"}
    TANK -->|no| BLK["Block, alert: tank low"]
    TANK -->|yes| ON["Request pump on via ACT-03, log start"]
    PU -->|yes| STOP{"Moisture at or above stop threshold, or max run time reached?"}
    STOP -->|no| LOW{"Tank below minimum?"}
    LOW -->|yes| OFF["Request pump off, alert"]
    LOW -->|no| KEEP["Keep pumping"]
    STOP -->|yes| OFF2["Request pump off, record volume and time"]
    NA --> E(["End"])
    NO --> E
    BLK --> E
    ON --> E
    OFF --> E
    OFF2 --> E
    KEEP --> E
```

Figure FT-DOC-17-4: ACT-04 automatic irrigation. Source: `diagrams/FT-DOC-17_Fig-4.mmd`. FR: FR-M08-01, FR-M08-04..06, FR-M09-02, FR-M09-03.

## 6. ACT-05 – AI image screening with abstain

```mermaid
flowchart TD
    S(["Operator uploads crop image"]) --> V{"File type and size valid?"}
    V -->|no| RJ["Reject with message"]
    V -->|yes| TASK["Send to AI service for selected task"]
    TASK --> RUN["Model loads by name and version, predicts"]
    RUN --> CONF{"Confidence at or above threshold and input supported?"}
    CONF -->|no| ABS["Return abstain with reason"]
    CONF -->|yes| OUT["Return class or detections with confidence"]
    ABS --> ST["Store result: model version, confidence, abstain flag"]
    OUT --> ST
    ST --> SHOW["Show result with confidence, label and limitation text"]
    SHOW --> AD{"Verified advisory entry exists?"}
    AD -->|yes| ADV["Offer advisory link"]
    AD -->|no| NONE["No advisory offered"]
    ADV --> E(["End"])
    NONE --> E
    RJ --> E
```

Figure FT-DOC-17-5: ACT-05 AI screening. Source: `diagrams/FT-DOC-17_Fig-5.mmd`. FR: FR-M19-01..06, FR-M20-01..06, FR-M21-01, FR-M22-01..04.

## 7. ACT-06 – Fertilizer recommendation validation

```mermaid
flowchart TD
    S(["Operator opens fertilizer form"]) --> IN["Select crop (7 approved) and growth stage, enter soil test values"]
    IN --> V1{"Crop present?"}
    V1 -->|no| R1["Reject: crop required"]
    V1 -->|yes| V2{"Growth stage present and valid for crop?"}
    V2 -->|no| R2["Reject: growth stage required"]
    V2 -->|yes| V3{"Required soil fields present? (pH, N-P-K minimum)"}
    V3 -->|no| R3["Reject: list missing fields"]
    V3 -->|yes| R4{"Values in valid range?"}
    R4 -->|no| R5["Reject: field out of range"]
    R4 -->|yes| ENG["Apply rule set for crop and stage"]
    ENG --> RES["Return inputs, units, rule version, reasoning"]
    RES --> ST["Store recommendation with inputs and version"]
    ST --> SHOW["Show with limitation text"]
    R1 --> E(["End"])
    R2 --> E
    R3 --> E
    R5 --> E
    SHOW --> E
```

Figure FT-DOC-17-6: ACT-06 fertilizer recommendation. Source: `diagrams/FT-DOC-17_Fig-6.mmd`. FR: FR-M21-02..06.

## 8. ACT-07 – Emergency stop and reset

```mermaid
flowchart TD
    S(["Operator presses physical E-stop"]) --> CUT["Actuator power removed in hardware"]
    CUT --> SENSE{"E-stop sense input reports active?"}
    SENSE -->|yes| PUB["Firmware publishes estop_active event"]
    SENSE -->|no| WAIT["Hardware still cut power, state unknown to firmware"]
    PUB --> BK["Backend records safety event, alert, updates Twin"]
    BK --> LOCK["Backend blocks movement and pump commands"]
    LOCK --> HOLD["Stay stopped. No auto-resume"]
    HOLD --> REL{"Operator releases E-stop on site and resets"}
    REL --> CLR["Firmware publishes estop_reset, device stays stopped"]
    CLR --> OP{"Operator sends new explicit command?"}
    OP -->|yes| NORM["Normal command flow ACT-03"]
    OP -->|no| HOLD
    NORM --> E(["End"])
    WAIT --> E
```

Figure FT-DOC-17-7: ACT-07 emergency stop. Source: `diagrams/FT-DOC-17_Fig-7.mmd`. FR: FR-M17-01, FR-M17-05, FR-M08-06; HR-02, HR-08.

## 9. Activity to requirement traceability

| Activity | FR / HR | Test group |
|---|---|---|
| ACT-01 | FR-M01-01..05 | TC-AUTH |
| ACT-02 | FR-M12-01..05, FR-M04-01 | TC-MQTT, TC-SOIL |
| ACT-03 | FR-M06-01..06, FR-M17-02, FR-M17-04 | TC-CTRL, TC-SAFE |
| ACT-04 | FR-M08-01..06, FR-M09-02, FR-M09-03 | TC-IRR, TC-WATER |
| ACT-05 | FR-M19..M22 | TC-AI, TC-ADV |
| ACT-06 | FR-M21-02..06 | TC-AI |
| ACT-07 | FR-M17-01, FR-M17-05, FR-M08-06, HR-02, HR-08 | TC-SAFE |
