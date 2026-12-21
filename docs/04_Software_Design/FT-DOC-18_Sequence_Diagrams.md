# FT-DOC-18 – UML Sequence Diagrams

| Field | Value |
|---|---|
| Document ID | FT-DOC-18 |
| Title | UML Sequence Diagrams |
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

This document shows the main runtime interactions as sequence diagrams. Sequence IDs (`SEQ-nn`) are fixed. Participants use component IDs from FT-DOC-09. All diagrams are `Proposed design`.

## 2. SEQ-01 – Login and token use

```mermaid
sequenceDiagram
    participant UI as Dashboard
    participant API as C-API
    participant AU as C-AUTH
    participant DB as C-DB
    UI->>API: POST /auth/login (username, password)
    API->>AU: verify credentials
    AU->>DB: read user by username
    DB-->>AU: user record with password hash
    alt valid and enabled
        AU-->>API: access token with role
        API-->>UI: 200 token and role
        UI->>API: later request with Bearer token
        API->>AU: check token and role
        AU-->>API: allowed
    else invalid or disabled
        AU-->>API: reject
        API-->>UI: 401 error
    end
```

Figure FT-DOC-18-1: SEQ-01 login. Source: `diagrams/FT-DOC-18_Fig-1.mmd`. FR: FR-M01-01..03.

## 3. SEQ-02 – Telemetry from device to dashboard and Digital Twin

```mermaid
sequenceDiagram
    participant FW as Device (ESP32 or simulator)
    participant BR as C-BROKER
    participant MQ as C-MQTT
    participant ING as C-INGEST
    participant DB as C-DB
    participant ST as C-STATE
    participant WS as C-WS
    participant UI as Dashboard
    participant DT as Digital Twin
    FW->>BR: publish farmtwin/v1/{device_id}/telemetry
    Note over FW: source = measured (firmware) or simulated (simulator)
    BR->>MQ: deliver message
    MQ->>ING: validate schema, ranges, msg_id dedupe
    alt valid
        ING->>DB: insert telemetry (source, UTC time, schema_version)
        ING->>ST: update snapshot for device_id
        ST->>WS: telemetry.update
        WS-->>UI: live values with timestamp and source label
        WS-->>DT: state event
        DT->>DT: update indicators and sensor values, no position math
    else invalid
        ING->>ING: reject and log
    end
```

Figure FT-DOC-18-2: SEQ-02 telemetry path. Source: `diagrams/FT-DOC-18_Fig-2.mmd`. FR: FR-M04-01, FR-M12-01..05, FR-M12-07, FR-M11-02, FR-M11-04.

## 4. SEQ-03 – Command with acknowledgement and timeout

```mermaid
sequenceDiagram
    participant UI as Dashboard
    participant API as C-API
    participant CMD as C-CMD
    participant SAFE as C-SAFE
    participant MQ as C-MQTT
    participant BR as C-BROKER
    participant FW as Device
    participant WS as C-WS
    UI->>API: POST /devices/{id}/commands (move_forward)
    API->>CMD: create command_id, state = pending
    CMD->>SAFE: check interlocks
    alt blocked
        SAFE-->>CMD: refused, reason
        CMD-->>API: state = stopped_safety
        API-->>UI: 409 with reason
    else allowed
        CMD->>MQ: publish cmd (command_id, expires_at)
        MQ->>BR: farmtwin/v1/{device_id}/cmd
        CMD->>WS: command.update (sent)
        WS-->>UI: show sent
        BR->>FW: deliver cmd
        FW->>FW: check expiry, interlocks, mode
        alt device accepts
            FW->>BR: publish ack (command_id, status = executed)
            BR->>MQ: deliver ack
            MQ->>CMD: match command_id
            CMD->>WS: command.update (acknowledged)
            WS-->>UI: show acknowledged
        else device rejects
            FW->>BR: publish ack (command_id, status = rejected, reason)
            BR->>MQ: deliver ack
            MQ->>CMD: match command_id
            CMD->>WS: command.update (rejected)
            WS-->>UI: show rejected with reason
        else no ACK before timeout
            CMD->>CMD: mark failed, publish stop command
            CMD->>WS: command.update (failed)
            WS-->>UI: show failed
        end
    end
```

Figure FT-DOC-18-3: SEQ-03 command and ACK. Source: `diagrams/FT-DOC-18_Fig-3.mmd`. FR: FR-M06-01..06, FR-M12-06, NFR-REL-03.

## 5. SEQ-04 – Obstacle stop reported by firmware

```mermaid
sequenceDiagram
    participant US as Ultrasonic sensor
    participant FW as C-FW
    participant BR as C-BROKER
    participant MQ as C-MQTT
    participant SAFE as C-SAFE
    participant AL as C-ALERT
    participant ST as C-STATE
    participant WS as C-WS
    participant UI as Dashboard
    US->>FW: distance below limit
    FW->>FW: stop motors locally (L2 safety, no network needed)
    FW->>BR: publish event (obstacle_stop)
    BR->>MQ: deliver event
    MQ->>SAFE: record safety event
    SAFE->>AL: raise alert (warning or critical)
    SAFE->>ST: movement = stopped, fault active
    ST->>WS: state event
    WS-->>UI: show stop, alert, disable movement
```

Figure FT-DOC-18-4: SEQ-04 obstacle stop. Source: `diagrams/FT-DOC-18_Fig-4.mmd`. FR: FR-M06-04, FR-M13-02, FR-M17-06.

## 6. SEQ-05 – Automatic irrigation cycle

```mermaid
sequenceDiagram
    participant FW as Device
    participant BR as C-BROKER
    participant MQ as C-MQTT
    participant ING as C-INGEST
    participant IRR as C-IRR
    participant SAFE as C-SAFE
    participant CMD as C-CMD
    participant WS as C-WS
    participant UI as Dashboard
    FW->>BR: telemetry (soil moisture, tank level, pump state)
    BR->>MQ: deliver
    MQ->>ING: validate and store
    ING->>IRR: evaluate device in auto mode
    IRR->>SAFE: interlock check (E-stop, tank level, online)
    alt start allowed
        SAFE-->>IRR: allowed
        IRR->>CMD: request pump_on
        CMD->>BR: publish cmd pump_on
        BR->>FW: deliver pump_on
        FW->>BR: ack pump_on
        BR->>CMD: ack
        CMD->>WS: command.update and pump state
        WS-->>UI: pump on
    else stop condition or block
        SAFE-->>IRR: blocked or stop needed
        IRR->>CMD: request pump_off (if on)
        CMD->>BR: publish cmd pump_off
        IRR->>WS: irrigation event logged with volume and time
        WS-->>UI: pump off, event shown
    end
```

Figure FT-DOC-18-5: SEQ-05 automatic irrigation. Source: `diagrams/FT-DOC-18_Fig-5.mmd`. FR: FR-M08-01..06, FR-M09-02, FR-M09-03.

## 7. SEQ-06 – AI disease screening

```mermaid
sequenceDiagram
    participant UI as Dashboard
    participant API as C-API
    participant AIR as C-AIREST
    participant AIS as C-AISERV
    participant REG as C-MODELS
    participant DB as C-DB
    UI->>API: POST /ai/disease (image)
    API->>API: check role, file type, size
    API->>AIR: forward image
    AIR->>AIS: POST /v1/disease/predict
    AIS->>REG: load model name and version
    REG-->>AIS: model handle
    AIS->>AIS: predict, apply confidence threshold
    alt confident and supported
        AIS-->>AIR: class, confidence, model version, limitation text
    else low confidence or unsupported
        AIS-->>AIR: abstain, reason, model version
    end
    AIR->>DB: store result (model version, confidence, abstain flag)
    AIR-->>API: result
    API-->>UI: show result with confidence, abstain state, limitation text
    Note over UI: Result is never labelled a confirmed agronomic diagnosis.
```

Figure FT-DOC-18-6: SEQ-06 disease screening. Source: `diagrams/FT-DOC-18_Fig-6.mmd`. FR: FR-M19-01..06.

## 8. SEQ-07 – Fertilizer recommendation and advisory lookup

```mermaid
sequenceDiagram
    participant UI as Dashboard
    participant API as C-API
    participant AIR as C-AIREST
    participant FERT as C-FERT
    participant KB as C-KB
    participant DB as C-DB
    UI->>API: POST /ai/fertilizer (crop, growth_stage, soil values)
    API->>AIR: forward input
    AIR->>FERT: validate required fields
    alt fields missing
        FERT-->>AIR: 422 reject with missing field list
        AIR-->>UI: error message listing missing fields
    else fields valid
        FERT->>FERT: apply rules for crop and growth stage
        FERT-->>AIR: inputs, units, rule version, reasoning
        AIR->>DB: store recommendation with inputs and version
        AIR-->>UI: show recommendation with limitation text
    end
    UI->>API: GET /ai/advisory?crop=...&issue=...
    API->>AIR: forward query
    AIR->>KB: lookup crop and issue
    alt verified entry exists
        KB-->>AIR: entry with source citation and verification status
        AIR->>DB: store lookup
        AIR-->>UI: show advice with source and chemical warning if present
    else no entry
        KB-->>AIR: not found
        AIR-->>UI: verified guidance is not available
    end
```

Figure FT-DOC-18-7: SEQ-07 fertilizer and advisory. Source: `diagrams/FT-DOC-18_Fig-7.mmd`. FR: FR-M21-02..06, FR-M22-01..04.

## 9. SEQ-08 – Emergency stop and reset

```mermaid
sequenceDiagram
    participant OP as Operator on site
    participant HW as E-stop hardware (L1)
    participant FW as C-FW
    participant BR as C-BROKER
    participant MQ as C-MQTT
    participant SAFE as C-SAFE
    participant ST as C-STATE
    participant WS as C-WS
    participant UI as Dashboard
    OP->>HW: press latching E-stop
    HW->>HW: cut actuator power (motors and pump)
    FW->>BR: publish event estop_active (if sense input present)
    BR->>MQ: deliver event
    MQ->>SAFE: record event, block actuator commands
    SAFE->>ST: estop = active
    ST->>WS: state event
    WS-->>UI: show E-stop, disable controls
    OP->>HW: release and reset on site
    FW->>BR: publish event estop_reset, device stays stopped
    BR->>MQ: deliver event
    MQ->>SAFE: estop = cleared, but actuators still stopped
    SAFE->>ST: estop = cleared, movement = stopped
    ST->>WS: state event
    WS-->>UI: controls re-enabled, no automatic motion
    Note over UI,FW: A new explicit operator command is needed to move or pump again.
```

Figure FT-DOC-18-8: SEQ-08 emergency stop and reset. Source: `diagrams/FT-DOC-18_Fig-8.mmd`. FR: FR-M17-01, FR-M17-05, FR-M08-06; HR-02, HR-08.

## 10. SEQ-09 – Device offline detection

```mermaid
sequenceDiagram
    participant FW as Device
    participant BR as C-BROKER
    participant MQ as C-MQTT
    participant CMD as C-CMD
    participant AL as C-ALERT
    participant ST as C-STATE
    participant WS as C-WS
    participant UI as Dashboard
    FW--xBR: link lost (Wi-Fi drop or power loss)
    BR->>MQ: publish last will: status offline, retained
    MQ->>ST: device online = false
    ST->>WS: device.status offline
    WS-->>UI: show offline, last seen time, disable controls
    MQ->>CMD: fail pending commands
    CMD->>CMD: mark active commands failed, publish stop when broker returns
    MQ->>AL: raise communication loss alert
    Note over MQ,UI: If the will is lost, the offline monitor marks the device offline after the heartbeat timeout.
```

Figure FT-DOC-18-9: SEQ-09 device offline. Source: `diagrams/FT-DOC-18_Fig-9.mmd`. FR: FR-M02-02, FR-M12-04, FR-M13-02.

## 11. Traceability

| Sequence | Requirements | Components |
|---|---|---|
| SEQ-01 | FR-M01-01..03 | C-API, C-AUTH, C-DB |
| SEQ-02 | FR-M04-01, FR-M11-02, FR-M11-04, FR-M12-01..05, FR-M12-07 | C-FW, C-BROKER, C-MQTT, C-INGEST, C-STATE, C-WS, C-DT |
| SEQ-03 | FR-M06-01..06, FR-M12-06, NFR-REL-03 | C-CMD, C-SAFE, C-MQTT, C-FW |
| SEQ-04 | FR-M06-04, FR-M13-02, FR-M17-06 | C-FW, C-SAFE, C-ALERT |
| SEQ-05 | FR-M08-01..06, FR-M09-02, FR-M09-03 | C-IRR, C-SAFE, C-CMD |
| SEQ-06 | FR-M19-01..06 | C-AIREST, C-AISERV, C-MODELS |
| SEQ-07 | FR-M21-02..06, FR-M22-01..04 | C-FERT, C-KB |
| SEQ-08 | FR-M17-01, FR-M17-05, FR-M08-06, HR-02, HR-08 | E-stop hardware, C-FW, C-SAFE |
| SEQ-09 | FR-M02-02, FR-M12-04, FR-M13-02 | C-BROKER, C-MQTT, C-STATE, C-CMD, C-ALERT |

## 12. Open items

| Ref | Item |
|---|---|
| DEC-005 | Simulator parity with firmware on ACK and will |
| DEC-006 | WebSocket method |
| OQ-007 | E-stop sense input for the `estop_active` event |
| OQ-003 | Required soil fields for SEQ-07 |
