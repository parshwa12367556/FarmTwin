# FT-DOC-10 – Hardware Architecture Document

| Field | Value |
|---|---|
| Document ID | FT-DOC-10 |
| Title | Hardware Architecture Document |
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

This document describes the proposed hardware architecture of the rover. **No component is purchased, assembled or tested.** Every rating, interface, voltage and pin is `To be verified`. Detailed selection, GPIO, power budget, wiring and calibration are in FT-DOC-28..35 (Batch 5).

## 2. Hardware status

| Item | State |
|---|---|
| Purchase | Not done |
| Assembly | Not done |
| Component ratings | To be verified |
| Motor stall and start currents | To be verified (OQ-006) |
| Battery chemistry and capacity | To be verified (OQ-005) |
| GPIO assignments | Provisional; FT-DOC-30 (Batch 5) will finalize |
| Emergency stop design | Pending decision (DEC / OQ-007) |
| Fuse and protection values | To be verified |

## 3. Hardware block diagram

```mermaid
flowchart TB
    subgraph COMPUTE["Compute"]
        ESP["ESP32 DevKit V1 (3.3V logic)"]
    end
    subgraph SENSE["Sensing"]
        SM["Capacitive soil moisture sensor"]
        PH["Soil pH sensor + interface"]
        DHT["DHT22 temperature and humidity"]
        RAIN["Rain sensor"]
        GPS["NEO-6M GPS module"]
        US["Ultrasonic obstacle sensor"]
        TANK["Tank level sensor"]
        FLOW["Water flow sensor"]
    end
    subgraph ACT["Actuation"]
        DRV["2 x BTS7960 motor drivers (to be validated)"]
        MOT["4 x 12V geared DC motors"]
        PUMP["12V water pump + 2-4 nozzles"]
        RELAY["Relay / MOSFET pump driver"]
    end
    subgraph POWER["Power (proposed)"]
        SOL["Solar panel"]
        SCC["Solar charge controller"]
        BAT["12V rechargeable battery"]
        BUCK["Buck converters"]
        PROT["Fuses, master disconnect, protection"]
    end
    subgraph SAFE["Safety"]
        ESTOP["Physical emergency stop (latching, cuts actuator power)"]
        OBS["Obstacle stop (firmware)"]
        LVC["Low-battery protection"]
    end
    SM --> ESP
    PH --> ESP
    DHT --> ESP
    RAIN --> ESP
    GPS --> ESP
    US --> ESP
    TANK --> ESP
    FLOW --> ESP
    ESP --> DRV
    DRV --> MOT
    ESP --> RELAY
    RELAY --> PUMP
    SOL --> SCC
    SCC --> BAT
    BAT --> PROT
    PROT --> DRV
    PROT --> RELAY
    PROT --> BUCK
    BUCK --> ESP
    ESTOP --> PROT
    BAT -. battery voltage sense .-> ESP
```

Figure FT-DOC-10-1: Hardware block diagram. Source: `diagrams/FT-DOC-10_Fig-1.mmd`.

## 4. Subsystem descriptions

| ID | Subsystem | Components | Role | Status |
|---|---|---|---|---|
| HW-01 | Controller | ESP32 DevKit V1 | Reads sensors, drives motor drivers and pump switch, runs firmware, MQTT link | Approved baseline |
| HW-02 | Motor drive | 2 × BTS7960, 4 × 12V geared DC motors, 4-wheel chassis | Movement in four directions; driver rating must cover combined start and stall current | To be verified |
| HW-03 | Soil sensing | Capacitive soil moisture sensor; soil-compatible pH sensor and interface | Soil moisture and pH readings | To be verified |
| HW-04 | Weather sensing | DHT22; rain sensor | Air temperature, humidity, rain state | To be verified |
| HW-05 | Position sensing | NEO-6M GPS | Position, fix state, accuracy | To be verified |
| HW-06 | Obstacle sensing | Ultrasonic sensor | Distance for obstacle stop | To be verified |
| HW-07 | Water monitoring | Tank level sensor; flow sensor | Tank level, flow rate for volume and dry-run/leak checks | To be verified |
| HW-08 | Irrigation | 12V pump, tank, 2–4 nozzles, relay or MOSFET driver | Pump water through nozzles | To be verified |
| HW-09 | Power | Solar panel, solar charge controller, 12V battery, buck converters, fuses, master disconnect | Generate, store and distribute power safely | To be verified |
| HW-10 | Safety | Physical latching emergency stop, fuses, low-battery sensing | Remove actuator power; protect battery and wiring | To be verified |

## 5. Interface plan (provisional)

Exact pins and interfaces are fixed in FT-DOC-30 after board and part selection. This table shows the planned interface **type** only.

| Sensor / actuator | Signal type (provisional) | Logic level | Interface on ESP32 (type) | Notes |
|---|---|---|---|---|
| Soil moisture (capacitive) | Analog | 3.3V | ADC | Requires ADC calibration; ESP32 ADC is non-linear |
| Soil pH | Analog or digital (module dependent) | To be verified | ADC or UART/I2C | Must not expose 5V to ESP32 pins |
| DHT22 | Digital single-wire | 3.3V | GPIO | Pull-up resistor; read interval limit |
| Rain sensor | Analog or digital | 3.3V | ADC or GPIO | Module output level to be verified |
| NEO-6M GPS | UART serial | 3.3V | UART | Needs outdoor sky view |
| Ultrasonic | Digital trigger/echo | 5V modules need level shifting or divider | 2 × GPIO | Echo pin must not feed 5V into ESP32 |
| Tank level | Analog or digital | To be verified | ADC or GPIO | Type not yet selected |
| Water flow | Pulse | 5V modules need level shifting or divider | GPIO interrupt | Count pulses per litre (to be calibrated) |
| Motor drivers (BTS7960) | PWM + direction | 3.3V/5V logic (to verify) | PWM + GPIO | 2 drivers for 4 motors (2 motors per driver, to verify) |
| Pump driver | Digital ON/OFF | 3.3V control, 12V load | GPIO via module | Flyback protection; relay or MOSFET |
| Battery voltage sense | Analog via divider | ≤ 3.3V into ESP32 | ADC | Divider values to be calculated |
| Emergency stop | Hardware in actuator power path | — | Optional sense input (GPIO) | Must cut power directly, not only signal the ESP32 |

**Electrical rule:** ESP32 GPIO is 3.3V and is **not 5V tolerant**. Use level shifting or a voltage divider wherever a 5V signal returns to the ESP32. This rule is `Approved baseline`.

## 6. Power architecture (provisional)

```mermaid
flowchart LR
    SOL["Solar panel"] --> SCC["Solar charge controller"]
    SCC --> BAT["12V battery"]
    BAT --> MD["Master battery disconnect"]
    MD --> F1["Main fuse"]
    F1 --> ESTOP["Emergency stop (latching)"]
    ESTOP --> BR1["Fuse: motor driver 1"]
    ESTOP --> BR2["Fuse: motor driver 2"]
    ESTOP --> FP["Fuse: pump"]
    BR1 --> D1["BTS7960 #1 (2 motors)"]
    BR2 --> D2["BTS7960 #2 (2 motors)"]
    FP --> PR["Relay / MOSFET pump driver"]
    ESTOP --> B1["Buck converter: 5V rail"]
    ESTOP --> B2["Buck converter: sensor/aux rail"]
    B1 --> ESP["ESP32 DevKit V1 (5V input / 3.3V logic)"]
    B2 --> SENS["Sensors (per their rated voltage)"]
    MD -. voltage sense via divider .-> ESP
```

Figure FT-DOC-10-2: Provisional power tree. Source: `diagrams/FT-DOC-10_Fig-2.mmd`.

Rules and open points:

1. The emergency stop sits in the actuator power path so it removes motor and pump power directly. Its exact wiring is `Pending decision` (OQ-007).
2. Fuse values cannot be chosen until motor stall current, pump current and wire gauge are known (FT-DOC-31).
3. The ESP32 supply, sensor rails and logic levels must be checked against actual modules.
4. The 12V battery must power motors and pump together only if the measured power budget allows it (ASM-009).
5. Low-battery protection must stop actuators before the battery is damaged. The sense point and thresholds are `To be verified`.

## 7. Physical layout (concept)

| Location | Items |
|---|---|
| Chassis deck, front | Ultrasonic sensor (forward-facing), GPS antenna with sky view |
| Chassis deck, mid | Solar panel (above battery and electronics bay), electronics enclosure |
| Chassis deck, rear | Water tank, pump, nozzles at the side or rear |
| Under deck | Battery in a protected holder, motor drivers with heat clearance |
| Probe zone | Soil moisture and pH probes lowered or inserted at the observation point by hand; no automatic lowering mechanism in scope |
| Operator access | Master disconnect and emergency stop reachable from outside the rover body |

Exact dimensions, clearances and fixings are in FT-DOC-32 and FT-DOC-35 (Batch 5). No dimensions are claimed yet.

## 8. Safety requirements (hardware)

| ID | Requirement | Verification | Label |
|---|---|---|---|
| HR-01 | ESP32 pins receive no voltage above 3.3V. | Voltage check on every input at assembly | Approved baseline |
| HR-02 | A physical latching emergency stop removes actuator power. | Test: press, verify motor and pump rails are dead; verify no auto-resume | Approved baseline |
| HR-03 | A master battery disconnect removes all battery power. | Test: open switch, verify no live rails | Approved baseline |
| HR-04 | Fuses protect motor, pump and main branches. | Visual check against power budget | Approved baseline |
| HR-05 | Low-battery condition stops actuators before battery damage. | Simulated threshold test, then hardware test | Approved baseline |
| HR-06 | Movement stops on obstacle detection. | Approaching-block test at safe low speed | Approved baseline |
| HR-07 | Movement and pump stop on command timeout or link loss. | Disconnect link test | Approved baseline |
| HR-08 | No automatic resume after emergency stop. | Test after E-stop release | Approved baseline |
| HR-09 | Irrigation tests use clean water only. | Test plan check | Approved baseline |
| HR-10 | No pesticide or chemical spray hardware or logic. | Design review | Approved baseline |
| HR-11 | All connector, wire and fuse ratings cover measured load with margin. | FT-DOC-31 calculation | To be verified |
| HR-12 | Emergency stop and disconnect are reachable at all times. | Inspection at assembly | Approved baseline |

## 9. Hardware traceability

| Module | Hardware dependency |
|---|---|
| M04 | Soil moisture sensor, pH sensor and interface |
| M05 | DHT22, rain sensor |
| M06 | Chassis, 4 motors, 2 BTS7960 drivers, obstacle sensor |
| M07 | NEO-6M GPS |
| M08 | Pump, relay/MOSFET, nozzles, tank, flow and level sensors |
| M09 | Tank level sensor, flow sensor |
| M10 | Battery, solar panel, charge controller, buck converters, voltage sense |
| M11 | No direct hardware; uses reported state |
| M12 | ESP32 and network link |
| M17 | Emergency stop, fuses, low-battery sense, obstacle sensor, firmware interlocks |

## 10. Open items

| Ref | Item |
|---|---|
| OQ-005 | Battery chemistry, capacity, solar panel rating |
| OQ-006 | Motor stall and starting current |
| OQ-007 | Emergency stop wiring method |
| ASM-009 | Power budget for motors and pump together |
| ASM-011 | ESP32 pin count |
| DEC-010 | Purchase timing |
| FT-DOC-29 | Component selection and verification checklist |
| FT-DOC-31 | Power budget and electrical safety calculations |
