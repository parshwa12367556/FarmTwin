# FT-DOC-07 – Functional and Non-Functional Requirements

| Field | Value |
|---|---|
| Document ID | FT-DOC-07 |
| Title | Functional and Non-Functional Requirements |
| Version | 0.1.0 |
| Status | Draft – for review |
| Date | 2026-12-21 |
| Owner | Individual Developer (Project Owner) |
| Applies to | FarmTwin – Smart Agricultural Rover |

## Revision history

| Version | Date | Author | Change |
|---|---|---|---|
| 0.1.0 | 2026-12-21 | Developer | Initial draft (Batch 2) |

## 1. Purpose

This document holds the functional requirements (FR) and non-functional requirements (NFR) for all 22 approved modules. Each requirement links to one or more stakeholder requirements (SR) in FT-DOC-06 and objectives (OBJ) in FT-DOC-03. No new product modules are added. Requirements use IDs from FT-PM-02.

## 2. How to read the tables

- **Priority** – MoSCoW: `Must`, `Should`, `Could`.
- **SR** – stakeholder requirement IDs this FR satisfies. A dash means the FR supports a baseline rule directly.
- **OBJ** – objective IDs from FT-DOC-03.
- **Phase** – implementation phase (PH-01..PH-14).
- **Test group** – planned test case group. Test case IDs (`TC-...`) are defined in Batch 7.
- All FR and NFR are `Proposed design` unless marked `Approved baseline`. No FR is `Implemented` or `Tested`.

## 3. Functional requirements

### M01 – Authentication and User Management (PH-04)

| ID | Requirement | Priority | SR | OBJ | Test group | Label |
|---|---|---|---|---|---|---|
| FR-M01-01 | The system shall let a user log in with a username and password. Passwords shall be stored only as a salted hash. | Must | SR-18 | OBJ-14 | TC-AUTH | Proposed design |
| FR-M01-02 | The system shall enforce three roles (administrator, operator, viewer) on every protected API route. | Must | SR-18 | OBJ-14 | TC-AUTH | Proposed design |
| FR-M01-03 | The system shall issue a time-limited access token on login and shall end the session on logout. | Must | SR-18 | OBJ-14 | TC-AUTH | Proposed design |
| FR-M01-04 | An administrator shall be able to create, disable and change the role of a user. | Should | SR-18 | OBJ-14 | TC-AUTH | Proposed design |
| FR-M01-05 | The system shall delay or lock login after repeated failed attempts and shall log the event. | Should | SR-22 | OBJ-14 | TC-AUTH | Proposed design |

### M02 – Robot and Device Management (PH-04)

| ID | Requirement | Priority | SR | OBJ | Test group | Label |
|---|---|---|---|---|---|---|
| FR-M02-01 | An administrator shall be able to register a device with a unique device ID, a name and a device secret. | Must | SR-01 | OBJ-01 | TC-DEV | Proposed design |
| FR-M02-02 | The system shall mark a device online or offline from its heartbeat or telemetry time against a configurable timeout. | Must | SR-19 | OBJ-13 | TC-DEV | Proposed design |
| FR-M02-03 | The system shall list all registered devices with their name, type (rover or simulator), online state and last-seen time. | Must | SR-01 | OBJ-01 | TC-DEV | Proposed design |
| FR-M02-04 | An administrator shall be able to edit or disable a device. A disabled device shall not publish accepted telemetry. | Must | SR-01 | OBJ-01 | TC-DEV | Proposed design |
| FR-M02-05 | The system shall store each device's MQTT credentials for broker authentication and shall not show the secret after creation. | Must | SR-18 | OBJ-14 | TC-MQTT | Proposed design |

### M03 – Main Dashboard (PH-02, PH-03)

| ID | Requirement | Priority | SR | OBJ | Test group | Label |
|---|---|---|---|---|---|---|
| FR-M03-01 | The dashboard shall show the latest soil moisture, soil pH, air temperature, humidity and rain status for the selected device, each with a timestamp and source label. | Must | SR-01, SR-19 | OBJ-01, OBJ-02 | TC-DASH | Proposed design |
| FR-M03-02 | The dashboard shall show device online state, pump state, tank level, battery level and the count of open alerts. | Must | SR-02, SR-06 | OBJ-05, OBJ-06 | TC-DASH | Proposed design |
| FR-M03-03 | The dashboard shall have a layout that works on desktop and mobile screen widths, with navigation to every module view. | Should | SR-17 | OBJ-07 | TC-UI | Proposed design |
| FR-M03-04 | The dashboard shall update live state over WebSocket without a page reload. On disconnect it shall show a reconnecting state. | Must | SR-19 | OBJ-13 | TC-DASH | Proposed design |
| FR-M03-05 | The dashboard shall show the state of the most recent command to each device: sent, acknowledged or failed. | Must | SR-03, SR-19 | OBJ-03 | TC-CTRL | Proposed design |

### M04 – Soil Monitoring (PH-05)

| ID | Requirement | Priority | SR | OBJ | Test group | Label |
|---|---|---|---|---|---|---|
| FR-M04-01 | The backend shall accept and store soil moisture and soil pH telemetry with device ID, UTC timestamp, source (measured or simulated) and schema version. | Must | SR-01, SR-19 | OBJ-01 | TC-SOIL | Proposed design |
| FR-M04-02 | The dashboard shall show the latest soil moisture and pH values and a time-series chart for a selected range. | Must | SR-01 | OBJ-01 | TC-SOIL | Proposed design |
| FR-M04-03 | The system shall show both raw and calibrated soil values where a calibration is configured, with the calibration date. | Should | SR-01 | OBJ-01 | TC-SOIL | Proposed design |
| FR-M04-04 | The system shall store configurable soil moisture thresholds per device and per crop profile. | Must | SR-01 | OBJ-01 | TC-SET | Proposed design |
| FR-M04-05 | The system shall mark a sensor value as stale when no new sample arrives within a configurable time and shall show this on the dashboard. | Should | SR-01 | OBJ-01 | TC-SOIL | Proposed design |

### M05 – Environmental Monitoring (PH-05)

| ID | Requirement | Priority | SR | OBJ | Test group | Label |
|---|---|---|---|---|---|---|
| FR-M05-01 | The backend shall accept and store air temperature, humidity and rain status telemetry. | Must | SR-01 | OBJ-02 | TC-ENV | Proposed design |
| FR-M05-02 | The dashboard shall show the latest temperature, humidity and rain status and a time-series chart. | Must | SR-01 | OBJ-02 | TC-ENV | Proposed design |
| FR-M05-03 | The system shall detect a rain event from the rain sensor and record start and end times. | Should | SR-01 | OBJ-02 | TC-ENV | Proposed design |
| FR-M05-04 | The system shall reject readings outside the physical range of the DHT22 and shall log the rejection. | Must | SR-01 | OBJ-02 | TC-ENV | Proposed design |
| FR-M05-05 | The system shall raise an alert when temperature or humidity crosses a configured threshold. | Should | SR-06 | OBJ-02 | TC-ALERT | Proposed design |

### M06 – Robot Movement and Control (PH-06)

| ID | Requirement | Priority | SR | OBJ | Test group | Label |
|---|---|---|---|---|---|---|
| FR-M06-01 | An operator shall be able to send forward, backward, left, right and stop commands to a device. Speed shall be capped at a configured maximum. | Must | SR-03 | OBJ-03 | TC-CTRL | Proposed design |
| FR-M06-02 | The backend shall allow only one active movement command per device. A new command shall be rejected while one is unacknowledged. | Must | SR-03 | OBJ-03 | TC-CTRL | Proposed design |
| FR-M06-03 | A command without an acknowledgement within the command timeout shall be marked failed and a stop command shall be published. | Must | SR-03 | OBJ-03 | TC-CTRL | Approved baseline |
| FR-M06-04 | The system shall stop movement when the obstacle sensor reports an object within the configured distance. | Must | SR-04 | OBJ-03 | TC-SAFE | Approved baseline |
| FR-M06-05 | The system shall reject movement commands while the emergency stop is active, the battery is low, or the device is offline. | Must | SR-05, SR-06 | OBJ-03, OBJ-06 | TC-SAFE | Approved baseline |
| FR-M06-06 | The dashboard shall show each movement command with its state (sent, acknowledged, failed, stopped by safety rule). | Must | SR-03, SR-19 | OBJ-03 | TC-CTRL | Proposed design |

### M07 – GPS Tracking and Mapping (PH-06)

| ID | Requirement | Priority | SR | OBJ | Test group | Label |
|---|---|---|---|---|---|---|
| FR-M07-01 | The backend shall accept and store GPS latitude, longitude, fix state and accuracy when reported by the device. | Must | SR-07 | OBJ-04 | TC-GPS | Proposed design |
| FR-M07-02 | The dashboard shall show the device position on a Leaflet map with a marker and an accuracy circle. | Should | SR-07 | OBJ-04 | TC-GPS | Proposed design |
| FR-M07-03 | The dashboard shall draw the recorded track for a selected time range. | Should | SR-07 | OBJ-04 | TC-GPS | Proposed design |
| FR-M07-04 | The system shall drop or flag a GPS report with no valid fix and shall not plot it as a position. | Must | SR-07 | OBJ-04 | TC-GPS | Proposed design |
| FR-M07-05 | The system shall label GPS position as measured data and shall not show estimated movement as a GPS position. | Must | SR-07, SR-19 | OBJ-04 | TC-GPS | Proposed design |

### M08 – Smart Irrigation Management (PH-07)

| ID | Requirement | Priority | SR | OBJ | Test group | Label |
|---|---|---|---|---|---|---|
| FR-M08-01 | The system shall start irrigation when soil moisture falls below the start threshold and stop it when moisture reaches the stop threshold (hysteresis). | Must | SR-02 | OBJ-05 | TC-IRR | Proposed design |
| FR-M08-02 | An operator shall be able to switch the pump on and off manually, subject to all interlocks. | Must | SR-03 | OBJ-05 | TC-IRR | Proposed design |
| FR-M08-03 | The system shall block pump start when the tank is below the minimum level, the emergency stop is active, the device is offline or the command link is lost. | Must | SR-02, SR-05 | OBJ-05 | TC-SAFE | Approved baseline |
| FR-M08-04 | The system shall support irrigation modes off, manual and automatic per device. | Must | SR-02 | OBJ-05 | TC-IRR | Proposed design |
| FR-M08-05 | The system shall enforce a maximum continuous pump run time and shall log each irrigation event with start, end and pumped volume. | Must | SR-02 | OBJ-05 | TC-IRR | Proposed design |
| FR-M08-06 | The system shall not resume automatic irrigation after an emergency stop until an operator resets it. | Must | SR-05 | OBJ-05 | TC-SAFE | Approved baseline |

### M09 – Water Tank and Flow Management (PH-07)

| ID | Requirement | Priority | SR | OBJ | Test group | Label |
|---|---|---|---|---|---|---|
| FR-M09-01 | The backend shall accept and store tank level and water flow rate telemetry. | Must | SR-02 | OBJ-05 | TC-WATER | Proposed design |
| FR-M09-02 | The system shall calculate pumped volume from flow rate and time and shall store the result per irrigation event. | Should | SR-02 | OBJ-05 | TC-WATER | Proposed design |
| FR-M09-03 | The system shall raise an alert and block the pump when tank level falls below the minimum level. | Must | SR-02 | OBJ-05 | TC-WATER | Approved baseline |
| FR-M09-04 | The system shall raise a fault when flow is detected while the pump is commanded off, or when no flow is detected while the pump is commanded on. | Should | SR-22 | OBJ-05 | TC-WATER | Proposed design |
| FR-M09-05 | The dashboard shall show tank level as a percentage, the current flow rate and the pump state. | Must | SR-02 | OBJ-05 | TC-WATER | Proposed design |

### M10 – Battery and Solar Power Management (PH-07)

| ID | Requirement | Priority | SR | OBJ | Test group | Label |
|---|---|---|---|---|---|---|
| FR-M10-01 | The backend shall accept and store battery voltage, battery level and solar charge telemetry. | Must | SR-06 | OBJ-06 | TC-PWR | Proposed design |
| FR-M10-02 | The dashboard shall show battery level, charging state and solar status, with a time-series chart. | Must | SR-06 | OBJ-06 | TC-PWR | Proposed design |
| FR-M10-03 | The system shall raise a low-battery alert when battery level falls below the configured limit. | Must | SR-06 | OBJ-06 | TC-ALERT | Proposed design |
| FR-M10-04 | The system shall block new motor and pump commands while the low-battery condition is active. | Must | SR-06 | OBJ-06 | TC-SAFE | Approved baseline |
| FR-M10-05 | The system shall reject battery or solar readings outside their physical range and log the rejection. | Must | SR-06 | OBJ-06 | TC-PWR | Proposed design |

### M11 – Real-Time Digital Twin (PH-09)

| ID | Requirement | Priority | SR | OBJ | Test group | Label |
|---|---|---|---|---|---|---|
| FR-M11-01 | The dashboard shall show a Three.js 3D model with chassis, four wheels, solar panel, sensor positions, water tank, pump indicator, battery indicator and GPS marker where supported. | Must | SR-08 | OBJ-07 | TC-TWIN | Approved baseline |
| FR-M11-02 | The Digital Twin shall update movement state (idle, moving, stopped) and pump state from live events. Wheel rotation shall be visual only and shall not be used as odometry. | Must | SR-08, SR-23 | OBJ-07 | TC-TWIN | Proposed design |
| FR-M11-03 | The Digital Twin shall show battery, solar, alert and fault state with a distinct visual indicator for each. | Must | SR-08, SR-06 | OBJ-06, OBJ-07 | TC-TWIN | Proposed design |
| FR-M11-04 | The Digital Twin shall label whether the displayed data is measured or simulated, and whether a movement state comes from a command, a confirmation or a GPS fix. | Must | SR-19 | OBJ-13 | TC-TWIN | Proposed design |
| FR-M11-05 | The Digital Twin shall show sensor telemetry values for the selected device and shall keep the last known value visible when the device goes offline, marked as stale. | Should | SR-08 | OBJ-07 | TC-TWIN | Proposed design |
| FR-M11-06 | The Digital Twin shall update within the target delay after a telemetry or state event, and the measured delay shall be recorded in FT-DOC-55. | Should | SR-08 | OBJ-07 | TC-TWIN | To be verified |

### M12 – IoT and Communication Management (PH-08)

| ID | Requirement | Priority | SR | OBJ | Test group | Label |
|---|---|---|---|---|---|---|
| FR-M12-01 | The backend shall connect to the MQTT broker, subscribe to telemetry and acknowledgement topics, and publish command topics. | Must | SR-19 | OBJ-13 | TC-MQTT | Proposed design |
| FR-M12-02 | All MQTT topics and payloads shall follow one schema and schema version defined in FT-DOC-25 and FT-DOC-27. | Must | SR-21 | OBJ-13 | TC-MQTT | Proposed design |
| FR-M12-03 | The broker shall require per-device credentials and shall allow a device to use only its own topics. | Must | SR-18 | OBJ-14 | TC-MQTT | Proposed design |
| FR-M12-04 | The backend shall mark a device offline after the configured heartbeat or telemetry timeout and shall raise an alert. | Must | SR-19 | OBJ-13 | TC-MQTT | Proposed design |
| FR-M12-05 | The backend shall validate each incoming message against the schema and shall reject and log malformed or unknown-version messages. | Must | SR-19 | OBJ-13 | TC-MQTT | Proposed design |
| FR-M12-06 | The backend shall correlate each acknowledgement with its command by command ID and shall update the command state. | Must | SR-03, SR-19 | OBJ-13 | TC-MQTT | Proposed design |
| FR-M12-07 | The backend shall broadcast new telemetry, command state, alert and device-state events to connected dashboard clients over WebSocket. | Must | SR-19 | OBJ-13 | TC-DASH | Proposed design |

### M13 – Alerts and Notification Management (PH-10)

| ID | Requirement | Priority | SR | OBJ | Test group | Label |
|---|---|---|---|---|---|---|
| FR-M13-01 | The system shall raise an alert when a sensor value crosses a configured threshold (soil moisture, temperature, humidity, tank level, battery). | Must | SR-06 | OBJ-06 | TC-ALERT | Proposed design |
| FR-M13-02 | The system shall record device fault and safety events (obstacle stop, emergency stop, timeout stop, low battery, communication loss) as alerts. | Must | SR-22 | OBJ-03, OBJ-06 | TC-SAFE | Approved baseline |
| FR-M13-03 | Each alert shall have a severity level (info, warning, critical), a timestamp, a device ID and a status (open, acknowledged, cleared). | Must | SR-22 | OBJ-06 | TC-ALERT | Proposed design |
| FR-M13-04 | An operator shall be able to acknowledge and clear an alert, subject to role permission. | Should | SR-22 | OBJ-06 | TC-ALERT | Proposed design |
| FR-M13-05 | The system shall suppress repeated alerts of the same type and device within a configurable cooldown period. | Should | SR-22 | OBJ-06 | TC-ALERT | Proposed design |
| FR-M13-06 | The system shall keep the alert history for review and export. | Must | SR-16, SR-22 | OBJ-06 | TC-ALERT | Proposed design |

### M14 – Historical Data and Analytics (PH-10)

| ID | Requirement | Priority | SR | OBJ | Test group | Label |
|---|---|---|---|---|---|---|
| FR-M14-01 | The system shall return telemetry history for a chosen device, sensor and time range, and the dashboard shall plot it with Chart.js. | Must | SR-16 | OBJ-13 | TC-HIST | Proposed design |
| FR-M14-02 | The system shall compute minimum, maximum and average for a selected sensor and range. | Should | SR-16 | OBJ-13 | TC-HIST | Proposed design |
| FR-M14-03 | The system shall support time-bucket aggregation (raw, hourly, daily) for long ranges. | Should | SR-16 | OBJ-13 | TC-HIST | Proposed design |
| FR-M14-04 | History views shall label each record as measured or simulated. | Must | SR-19 | OBJ-13 | TC-HIST | Proposed design |
| FR-M14-05 | History queries shall be limited to the authenticated user's permitted devices. | Must | SR-18 | OBJ-14 | TC-AUTH | Proposed design |

### M15 – Reports and Export (PH-10)

| ID | Requirement | Priority | SR | OBJ | Test group | Label |
|---|---|---|---|---|---|---|
| FR-M15-01 | The system shall export telemetry for a chosen device and time range as CSV. | Must | SR-16 | OBJ-13 | TC-REP | Proposed design |
| FR-M15-02 | The system shall export the alert log and command log as CSV. | Should | SR-16 | OBJ-13 | TC-REP | Proposed design |
| FR-M15-03 | The system shall produce a summary report (device, range, key statistics, alerts) as a downloadable document. | Could | SR-16 | OBJ-13 | TC-REP | Proposed design |
| FR-M15-04 | Every exported record shall include the source label (measured or simulated) and timestamps in UTC. | Must | SR-19 | OBJ-13 | TC-REP | Proposed design |

### M16 – Settings and Configuration (PH-03)

| ID | Requirement | Priority | SR | OBJ | Test group | Label |
|---|---|---|---|---|---|---|
| FR-M16-01 | An administrator shall be able to set sensor thresholds per device, with range validation. | Must | SR-01 | OBJ-01 | TC-SET | Proposed design |
| FR-M16-02 | The system shall store crop profiles for the seven approved crops, with thresholds and growth-stage lists per crop. | Must | SR-01, SR-12 | OBJ-01, OBJ-11 | TC-SET | Proposed design |
| FR-M16-03 | An administrator shall be able to set irrigation limits: start and stop moisture, maximum run time, minimum tank level. | Must | SR-02 | OBJ-05 | TC-SET | Proposed design |
| FR-M16-04 | The system shall keep a log of setting changes with user, time and previous value. | Should | SR-18 | OBJ-14 | TC-SET | Proposed design |
| FR-M16-05 | Invalid settings shall be rejected and shall not replace the active value. | Must | SR-18 | OBJ-14 | TC-SET | Proposed design |

### M17 – Safety and Fault Management (PH-06, PH-07)

| ID | Requirement | Priority | SR | OBJ | Test group | Label |
|---|---|---|---|---|---|---|
| FR-M17-01 | The system shall record the emergency stop state reported by the device and shall show it on the dashboard. | Must | SR-05 | OBJ-03 | TC-SAFE | Approved baseline |
| FR-M17-02 | The backend shall check safety interlocks before publishing any actuator command, as a second layer to firmware checks. | Must | SR-04, SR-05 | OBJ-03 | TC-SAFE | Approved baseline |
| FR-M17-03 | The system shall store fault codes reported by the device and show them with a short explanation. | Must | SR-22 | OBJ-03 | TC-SAFE | Proposed design |
| FR-M17-04 | The system shall command a safe stop when the command link is lost or a command times out. | Must | SR-04 | OBJ-03 | TC-SAFE | Approved baseline |
| FR-M17-05 | The system shall not resume actuators automatically after an emergency stop. Resume shall need an on-site reset and an operator command. | Must | SR-05 | OBJ-03 | TC-SAFE | Approved baseline |
| FR-M17-06 | The system shall log every safety event with type, device ID and UTC timestamp. | Must | SR-22 | OBJ-03 | TC-SAFE | Approved baseline |

### M18 – Testing and System Integration (PH-08, PH-14)

| ID | Requirement | Priority | SR | OBJ | Test group | Label |
|---|---|---|---|---|---|---|
| FR-M18-01 | A software telemetry simulator shall publish messages on the same MQTT topics and schema as the planned firmware, with a source label of simulated. | Must | SR-19, SR-21 | OBJ-13 | TC-INT | Proposed design |
| FR-M18-02 | The system shall support one end-to-end flow: simulator telemetry, dashboard update, command, acknowledgement and Digital Twin update. | Must | SR-23 | OBJ-07, OBJ-13 | TC-DEMO | Proposed design |
| FR-M18-03 | The backend shall provide a health endpoint that reports database, MQTT broker connection and AI service availability. | Should | SR-20 | OBJ-14 | TC-API | Proposed design |
| FR-M18-04 | The simulator shall be able to inject fault conditions (obstacle, low battery, low tank, missing heartbeat) for test cases. | Should | SR-04, SR-06, SR-22 | OBJ-03, OBJ-06 | TC-INT | Proposed design |

### M19 – AI Crop Identification and Disease Detection (PH-13)

| ID | Requirement | Priority | SR | OBJ | Test group | Label |
|---|---|---|---|---|---|---|
| FR-M19-01 | An operator shall be able to upload a crop image. The system shall check file type and size and reject invalid files. | Must | SR-09 | OBJ-08 | TC-AI | Approved baseline |
| FR-M19-02 | The AI service shall return a crop or disease class with a confidence score for a supported crop image; crop identification is limited to the seven approved crops. | Must | SR-09 | OBJ-08 | TC-AI | Approved baseline |
| FR-M19-03 | The service shall return an abstain result with a reason when confidence is below the threshold, the crop is unsupported, or the image quality is too low. | Must | SR-09, SR-14 | OBJ-08 | TC-AI | Approved baseline |
| FR-M19-04 | The system shall store each result with model name, model version, confidence, abstain flag, image reference and timestamp. | Must | SR-09 | OBJ-08 | TC-AI | Proposed design |
| FR-M19-05 | The result screen shall show the confidence, the abstain state and a limitation text, and shall not call the result a confirmed agronomic diagnosis. | Must | SR-14 | OBJ-08 | TC-AI | Approved baseline |
| FR-M19-06 | The system shall let the operator record a human confirmation or correction for a result. | Could | SR-09 | OBJ-08 | TC-AI | Proposed design |

### M20 – AI Pest Identification and Risk Detection (PH-13)

| ID | Requirement | Priority | SR | OBJ | Test group | Label |
|---|---|---|---|---|---|---|
| FR-M20-01 | An operator shall be able to upload an image for pest detection, with file type and size checks. | Must | SR-10 | OBJ-09 | TC-AI | Approved baseline |
| FR-M20-02 | The AI service shall return detected pest labels with bounding boxes and confidence scores. | Should | SR-10 | OBJ-09 | TC-AI | Approved baseline |
| FR-M20-03 | The service shall map detections to a risk level (low, medium, high, unable to assess) using documented thresholds. | Should | SR-10 | OBJ-09 | TC-AI | Proposed design |
| FR-M20-04 | The service shall return an abstain or unable-to-assess result when confidence is too low or the image is unsupported. No detection shall not be shown as "no pest". | Must | SR-10, SR-14 | OBJ-09 | TC-AI | Approved baseline |
| FR-M20-05 | The system shall store each result with model name, model version, detections, confidence, risk level and timestamp. | Must | SR-10 | OBJ-09 | TC-AI | Proposed design |
| FR-M20-06 | The result screen shall show confidence, risk level and limitation text, and shall not call the result a confirmed diagnosis. | Must | SR-14 | OBJ-09 | TC-AI | Approved baseline |

### M21 – AI Nutrient Deficiency and Fertilizer Recommendation (PH-13)

| ID | Requirement | Priority | SR | OBJ | Test group | Label |
|---|---|---|---|---|---|---|
| FR-M21-01 | The AI service shall return a nutrient deficiency class with a confidence score, or abstain, from an uploaded crop image. | Should | SR-11 | OBJ-10 | TC-AI | Approved baseline |
| FR-M21-02 | The fertilizer function shall accept structured input: crop (seven approved), growth stage (from the crop profile), and soil test values (at least pH and N-P-K; optional fields per OQ-003). | Must | SR-12 | OBJ-11 | TC-AI | Approved baseline |
| FR-M21-03 | The fertilizer function shall reject a request that has the crop name alone or lacks required soil or growth-stage fields, and shall state the missing fields. | Must | SR-12 | OBJ-11 | TC-AI | Approved baseline |
| FR-M21-04 | The recommendation shall include the input values used, units, the rule set or model version, and the reasoning in plain text. | Must | SR-12 | OBJ-11 | TC-AI | Proposed design |
| FR-M21-05 | The result screen shall show confidence where a model is used and a limitation text, and shall not present the output as a confirmed diagnosis. | Must | SR-14 | OBJ-11 | TC-AI | Approved baseline |
| FR-M21-06 | The system shall store each recommendation with its inputs, outputs, model or rule version and timestamp. | Must | SR-12 | OBJ-11 | TC-AI | Proposed design |

### M22 – AI Pest and Disease Management Advisory (PH-13)

| ID | Requirement | Priority | SR | OBJ | Test group | Label |
|---|---|---|---|---|---|---|
| FR-M22-01 | The advisory engine shall use a knowledge base of entries keyed by crop, issue type and issue name, held per FT-DOC-42. | Must | SR-13 | OBJ-12 | TC-ADV | Approved baseline |
| FR-M22-02 | Every advisory item shall show its verified source citation, verification status and date. | Must | SR-13 | OBJ-12 | TC-ADV | Approved baseline |
| FR-M22-03 | The engine shall not return an advisory entry that has no verified source. If no entry matches, it shall say that verified guidance is not available. | Must | SR-13 | OBJ-12 | TC-ADV | Approved baseline |
| FR-M22-04 | The engine shall not produce advice from unverified sources or free generation. It shall return only stored, sourced content. | Must | SR-13, SR-15 | OBJ-12 | TC-ADV | Approved baseline |
| FR-M22-05 | The system shall not give a pesticide dose or product prescription from image classification alone. Chemical options shall show a label-compliance and local-regulation warning and need human verification. | Must | SR-15 | OBJ-12 | TC-ADV | Approved baseline |
| FR-M22-06 | The advisory function shall let an operator search or filter by crop and issue. | Should | SR-13 | OBJ-12 | TC-ADV | Proposed design |

## 4. Non-functional requirements

| ID | Requirement | Target / measure | Verification | Label |
|---|---|---|---|---|
| NFR-PERF-01 | Live dashboard update delay after broker receipt | Target ≤ 2 s with one device and one browser; record measured delay | Load test on dev laptop | To be verified |
| NFR-PERF-02 | API read latency | Target p95 ≤ 500 ms for one device and 24 h of data on the dev laptop | API timing test | To be verified |
| NFR-PERF-03 | History query time | Target ≤ 3 s for 30 days of data with indexed timestamps | Database timing test | To be verified |
| NFR-PERF-04 | Digital Twin frame rate | Target ≥ 30 fps in the demo browser with one rover model | Manual measurement in PH-09 | To be verified |
| NFR-PERF-05 | AI inference time | Target ≤ 5 s per image on laptop CPU; measure and record | PH-13 measurement | To be verified |
| NFR-PERF-06 | Memory use | Backend, broker, database and browser fit within the 8 GB laptop | Measure during PH-14 | To be verified |
| NFR-SEC-01 | Password storage | Only salted hashes are stored; no plain-text password anywhere | Code review and DB check | Proposed design |
| NFR-SEC-02 | Session handling | Access token has a short expiry; logout ends the session | Auth test | Proposed design |
| NFR-SEC-03 | Authorization | Role check on every protected API route, server side | API test per role | Proposed design |
| NFR-SEC-04 | Device authentication | MQTT broker requires per-device credentials; devices can use only their own topics | MQTT test | Proposed design |
| NFR-SEC-05 | Input validation | All API input is validated for type, range and format; invalid input returns 4xx; no raw SQL string building | API test and code review | Proposed design |
| NFR-SEC-06 | Secret handling | Device secrets, passwords and keys live in an ignored env file, never in the repository | Repository check | Proposed design |
| NFR-SEC-07 | File upload safety | Only image types are accepted; size limit is enforced; file names are sanitized | AI upload test | Proposed design |
| NFR-REL-01 | Data durability | Committed telemetry survives backend and broker restart | Restart test | Proposed design |
| NFR-REL-02 | Offline detection | Device marked offline after a configurable missed heartbeat; timeout recorded in FT-DOC-25 | MQTT test | Proposed design |
| NFR-REL-03 | Command failure handling | An unacknowledged command is marked failed after the timeout and a stop command is published | Control test | Approved baseline |
| NFR-REL-04 | Safety layer independence | Backend interlocks refuse unsafe commands even if the device does not enforce them | Safety test with simulator | Approved baseline |
| NFR-REL-05 | Timestamp consistency | All stored timestamps are UTC in ISO-8601 with device ID | Database check | Proposed design |
| NFR-REL-06 | Offline demo | Dashboard, local AI and map work without internet at demo time; map uses cached tiles | Offline demo test | Proposed design |
| NFR-USE-01 | Responsive layout | Usable at 360 px phone width and 1366 px laptop width | UI check at both widths | Proposed design |
| NFR-USE-02 | Data source label | Every live value shows time and a measured or simulated label | Dashboard check | Proposed design |
| NFR-USE-03 | Command visibility | Command state (sent, acknowledged, failed) is always visible after an action | Control test | Proposed design |
| NFR-USE-04 | AI transparency | Confidence, abstain state and limitation text are visible on every AI result | AI UI test | Approved baseline |
| NFR-USE-05 | Error messages | Errors state the cause and the next action in plain English | UI review | Proposed design |
| NFR-USE-06 | Units | Every sensor value shows its unit | Dashboard check | Proposed design |
| NFR-MAINT-01 | Traceability | Every requirement carries an ID and traces to module, phase and test per FT-PM-02 | Document review | Approved baseline |
| NFR-MAINT-02 | Code structure | Code folders and files map one-to-one to module IDs M01–M22 | Code review | Proposed design |
| NFR-MAINT-03 | Naming rules | FT-PM-02 naming applies to code, documents, MQTT topics and database tables | Review per batch | Approved baseline |
| NFR-MAINT-04 | Configuration | Thresholds and settings are editable at runtime and kept in the database, not hard-coded | Settings test | Proposed design |
| NFR-MAINT-05 | Diagram consistency | Every diagram has a source file in `diagrams/` and matches the text | Review per batch | Approved baseline |
| NFR-COMP-01 | Platform | Runs on Windows with the approved stack only; no paid service required | Deployment test (TC-DEPLOY) | Approved baseline |
| NFR-COMP-02 | Browser | Works in current Chrome or Edge with WebGL enabled; Firefox where practical | Browser check | Proposed design |
| NFR-COMP-03 | Schema compatibility | Simulator and firmware use the same message schema version | MQTT integration test | Proposed design |
| NFR-COMP-04 | Schema change control | Database schema changes use tracked migrations, not manual edits | Migration check | Proposed design |
| NFR-COMP-05 | Reproducibility | Python dependencies are pinned in `requirements.txt` | Clean install test | Proposed design |
| NFR-DATA-01 | Telemetry record fields | Each record stores device ID, UTC time, values, source (measured or simulated) and schema version | Database check | Proposed design |
| NFR-DATA-02 | Invalid data handling | Out-of-range or malformed readings are rejected or flagged and never stored as valid | Database test | Proposed design |
| NFR-DATA-03 | Retention | No automatic deletion of history records without a configurable policy and an export path | Review | Proposed design |
| NFR-DATA-04 | AI result record | Stored with image reference, model name and version, confidence, abstain flag and timestamp | Database check | Proposed design |
| NFR-DATA-05 | Calibration record | Raw and calibrated values are kept, with calibration ID and date | Database check | Proposed design |

## 5. Traceability: stakeholder requirement to FR / NFR

| SR | FR / NFR items | Covered |
|---|---|---|
| SR-01 | FR-M03-01, FR-M04-01..05, FR-M05-01..04, FR-M16-01, FR-M16-02 | Yes |
| SR-02 | FR-M03-02, FR-M08-01, FR-M08-03, FR-M08-04, FR-M08-05, FR-M09-01..05, FR-M16-03 | Yes |
| SR-03 | FR-M03-05, FR-M06-01..03, FR-M06-06, FR-M08-02, FR-M12-06 | Yes |
| SR-04 | FR-M06-04, FR-M17-02, FR-M17-04, FR-M18-04 | Yes |
| SR-05 | FR-M06-05, FR-M08-03, FR-M08-06, FR-M17-01, FR-M17-02, FR-M17-05 | Yes |
| SR-06 | FR-M03-02, FR-M05-05, FR-M06-05, FR-M10-01..05, FR-M11-03, FR-M13-01, FR-M13-02, FR-M18-04 | Yes |
| SR-07 | FR-M07-01..05 | Yes |
| SR-08 | FR-M11-01..06 | Yes |
| SR-09 | FR-M19-01..06 | Yes |
| SR-10 | FR-M20-01..05 | Yes |
| SR-11 | FR-M21-01 | Yes |
| SR-12 | FR-M16-02, FR-M21-02, FR-M21-03, FR-M21-04, FR-M21-06 | Yes |
| SR-13 | FR-M22-01..04, FR-M22-06 | Yes |
| SR-14 | FR-M19-03, FR-M19-05, FR-M20-04, FR-M20-06, FR-M21-05, NFR-USE-04 | Yes |
| SR-15 | FR-M22-04, FR-M22-05 | Yes |
| SR-16 | FR-M13-06, FR-M14-01..03, FR-M15-01..03 | Yes |
| SR-17 | FR-M03-03, NFR-USE-01 | Yes |
| SR-18 | FR-M01-01..04, FR-M02-05, FR-M12-03, FR-M14-05, FR-M16-04, FR-M16-05 | Yes |
| SR-19 | FR-M02-02, FR-M03-01, FR-M03-04, FR-M03-05, FR-M04-01, FR-M06-06, FR-M07-05, FR-M11-04, FR-M12-01, FR-M12-02, FR-M12-04..07, FR-M18-01, FR-M14-04, FR-M15-04 | Yes |
| SR-20 | FR-M18-03, NFR-COMP-01, NFR-PERF-06 | Yes |
| SR-21 | FR-M12-02, FR-M18-01, NFR-COMP-03 | Yes |
| SR-22 | FR-M01-05, FR-M09-04, FR-M13-02, FR-M13-03..06, FR-M17-03, FR-M17-06, FR-M18-04 | Yes |
| SR-23 | FR-M11-02, FR-M18-02 | Yes |
| SR-24 | NFR-MAINT-03 | Yes |

## 6. Traceability: objective to SR and modules

| OBJ | SR items | Modules | Phase |
|---|---|---|---|
| OBJ-01 | SR-01 | M04, M16 | PH-05 |
| OBJ-02 | SR-01 | M05 | PH-05 |
| OBJ-03 | SR-03, SR-04, SR-05, SR-22 | M06, M17 | PH-06 |
| OBJ-04 | SR-07 | M07 | PH-06 |
| OBJ-05 | SR-02, SR-03 | M08, M09 | PH-07 |
| OBJ-06 | SR-06, SR-22 | M10, M13 | PH-07, PH-10 |
| OBJ-07 | SR-08, SR-17, SR-23 | M03, M11 | PH-09 |
| OBJ-08 | SR-09, SR-14 | M19 | PH-13 |
| OBJ-09 | SR-10, SR-14 | M20 | PH-13 |
| OBJ-10 | SR-11 | M21 | PH-13 |
| OBJ-11 | SR-12 | M21 | PH-13 |
| OBJ-12 | SR-13, SR-15 | M22 | PH-13 |
| OBJ-13 | SR-16, SR-19, SR-21 | M02, M12, M14, M15, M18 | PH-08, PH-10 |
| OBJ-14 | SR-18, SR-20, SR-24 | M01, M18 | All |

## 7. Coverage summary

| Check | Result |
|---|---|
| Modules with FR items | 22 of 22 |
| FR items | 119 |
| NFR items | 40 |
| SR items covered by at least one FR or NFR | 24 of 24 |
| Objectives covered | 14 of 14 |
| FR or NFR marked Implemented | 0 |
| FR or NFR marked Tested | 0 |

## 8. Open items

| Ref | Item | Affected FR |
|---|---|---|
| OQ-002 | Growth stage list per crop | FR-M16-02, FR-M21-02 |
| OQ-003 | Accepted soil test parameters | FR-M21-02 |
| DEC-007 | Final role model | FR-M01-02 |
| DEC-002 | Training framework for AI models | M19–M21 |
| DEC-009 | AI inference location (affects NFR-PERF-05) | M19–M21 |
| FT-DOC-30 | GPIO map and hardware limits | Firmware-side of M06, M17 |

## 9. Next step

Batch 7 test plans will give each test group a set of test case IDs (`TC-...`) and link them to these FR and NFR IDs.
