# FT-DOC-01 – Project Overview and Abstract

| Field | Value |
|---|---|
| Document ID | FT-DOC-01 |
| Title | Project Overview and Abstract |
| Version | 0.2.0 |
| Status | Draft – for review |
| Date | 2026-12-21 |
| Owner | Individual Developer (Project Owner) |
| Applies to | FarmTwin – Smart Agricultural Rover |

## Revision history

| Version | Date | Author | Change |
|---|---|---|---|
| 0.1.0 | 2026-12-21 | Developer | Initial draft (Batch 1) |
| 0.2.0 | 2026-12-21 | Developer | Recorded ADR-001: Next.js, React, TypeScript, CSS frontend; SQLite only database |

## 1. Abstract

FarmTwin is an integrated agricultural rover system for small-farm monitoring and crop support. The physical part is a four-wheel rover with an ESP32 controller, soil and weather sensors, GPS, obstacle sensing and a small water pump for threshold irrigation. The software part is a FastAPI backend, an MQTT link, a responsive web dashboard and a live 3D Digital Twin built with Three.js. AI services support crop disease identification, pest identification, nutrient deficiency identification and sourced pest and disease advice. Seven crops are in the first scope: sugarcane, paddy, groundnut, turmeric, chilli, jowar and tobacco.

The project starts in software with simulated telemetry. Hardware is documented as a baseline design and is not yet purchased. AI output is a decision aid with confidence and uncertainty, not a confirmed agronomic diagnosis. Chemical treatment is never applied automatically.

## 2. Project snapshot

| Field | Value |
|---|---|
| Project name | FarmTwin – Smart Agricultural Rover with AI-Powered Crop Advisory, IoT Monitoring, Automated Irrigation and Real-Time Digital Twin |
| Type | Integrated hardware and software academic project; possible hackathon entry |
| Domain | Agriculture technology, IoT, embedded systems, AI/ML, web development |
| Team | One individual developer |
| Environment | Windows laptop, 8 GB RAM; Google Colab for heavy AI training |
| Current stage | Phase 1 – Project Foundation (documentation only) |
| Hardware status | Not purchased, not assembled, not tested |
| Software status | No application code written |
| Repository | `FarmTwin`, git branch `main`, initial commit `092f685`, files `README.md`, `requirements.txt` and `.gitignore` are empty |

## 3. System overview

FarmTwin has five parts:

1. **Rover and sensors (proposed hardware).** Four 12V geared DC motors on a four-wheel chassis, driven through two BTS7960 drivers under validation. Sensors: capacitive soil moisture, soil pH with interface, DHT22 air temperature and humidity, rain, NEO-6M GPS, ultrasonic obstacle, tank level and water flow. Actuator: 12V pump with 2–4 nozzles. Power: 12V battery, solar panel and charge controller, with buck converters, fuses and protection.
2. **Firmware.** An ESP32 DevKit V1 running an Arduino-framework program. It reads sensors, publishes telemetry, accepts commands, enforces safety interlocks and sends acknowledgements.
3. **Backend.** Python with FastAPI and SQLAlchemy on SQLite. It stores devices, telemetry, alerts, users and AI results. It publishes commands and receives telemetry through MQTT with Mosquitto. It pushes live updates to the browser through WebSocket.
4. **AI services.** Five workstreams: disease classification, pest detection, nutrient deficiency classification, structured fertilizer recommendation, and a sourced advisory engine. Candidates are MobileNetV3-class CNNs, YOLOv8n, and Random Forest/XGBoost where data is structured.
5. **Frontend.** Next.js with React and TypeScript, styled with CSS. Chart.js shows charts, Three.js shows the 3D Digital Twin and Leaflet shows GPS maps. One responsive dashboard covers monitoring, control and AI results.

## 4. Initial crop scope

| Crop | Code | Status |
|---|---|---|
| Sugarcane | CR-SC | Approved baseline |
| Paddy (Rice) | CR-PD | Approved baseline |
| Groundnut | CR-GN | Approved baseline |
| Turmeric | CR-TU | Approved baseline |
| Chilli | CR-CH | Approved baseline |
| Jowar | CR-JW | Approved baseline |
| Tobacco | CR-TB | Approved baseline |

## 5. Software modules

All 22 modules below are an approved baseline. Detail for each module is in later batches.

| ID | Module | Main function |
|---|---|---|
| M01 | Authentication and User Management | Login, users, roles, sessions |
| M02 | Robot and Device Management | Register devices, device IDs, secrets, online state |
| M03 | Main Dashboard | Unified live overview and control entry |
| M04 | Soil Monitoring | Soil moisture, pH and related readings |
| M05 | Environmental Monitoring | Air temperature, humidity and rain |
| M06 | Robot Movement and Control | Move commands, stop, speed limits, interlocks |
| M07 | GPS Tracking and Mapping | Position display and track history on Leaflet |
| M08 | Smart Irrigation Management | Threshold and manual irrigation rules |
| M09 | Water Tank and Flow Management | Tank level, flow rate, pumped volume, run limits |
| M10 | Battery and Solar Power Management | Battery level, charge state, low-battery protection |
| M11 | Real-Time Digital Twin | Live Three.js rover model |
| M12 | IoT and Communication Management | MQTT connection, topics, device status, command ACK |
| M13 | Alerts and Notification Management | Threshold, fault and safety alerts |
| M14 | Historical Data and Analytics | Time-range queries and charts |
| M15 | Reports and Export | CSV/PDF export of records |
| M16 | Settings and Configuration | Thresholds, device settings, preferences |
| M17 | Safety and Fault Management | E-stop state, fault codes, interlocks, safe stop |
| M18 | Testing and System Integration | Integration flow and test support |
| M19 | AI Crop Identification and Disease Detection | Leaf image classification with confidence |
| M20 | AI Pest Identification and Risk Detection | Pest detection and risk level |
| M21 | AI Nutrient Deficiency and Fertilizer Recommendation | Deficiency classification and structured fertilizer advice |
| M22 | AI Pest and Disease Management Advisory | Sourced management guidance |

## 6. Implementation phases

Phase order is an approved baseline. Each phase has objectives, tasks, deliverables, tests, acceptance criteria, risks and completion evidence (FT-DOC-58, Batch 8).

| Phase | Name |
|---|---|
| PH-01 | Project Foundation |
| PH-02 | Frontend Foundation |
| PH-03 | Database and Backend |
| PH-04 | Authentication and Device Management |
| PH-05 | Sensor Monitoring |
| PH-06 | Robot Control and GPS |
| PH-07 | Irrigation and Power Management |
| PH-08 | MQTT/IoT Communication |
| PH-09 | Digital Twin |
| PH-10 | Alerts and Reporting |
| PH-11 | AI Dataset Preparation |
| PH-12 | AI Model Training |
| PH-13 | AI Integration and Real Hardware |
| PH-14 | Final Testing and Delivery |

## 7. Current status

| Item | Label | Note |
|---|---|---|
| Project brief, stack, modules, phases, crops, safety rules | Approved baseline | From the project brief |
| This documentation set | Proposed design | Being written in batches |
| Hardware selection and ratings | To be verified | Not purchased |
| Telemetry source | Pending decision | DEC-005 |
| Application code | Not implemented | No source files yet |
| Tests | Not tested | No test runs yet |

## 8. Constraints that shape the design

- One developer, 8 GB RAM, Windows, lightweight local tools.
- Software and simulation before hardware.
- No invented datasets, results, metrics, prices or test outcomes.
- Every AI result shows confidence and can abstain.
- No automatic chemical spraying.
- Safety first: physical emergency stop, fuses, low-battery protection, obstacle stop and timeout stop.

## 9. Related documents

| Document | Purpose |
|---|---|
| FT-DOC-02 | Why the system is needed |
| FT-DOC-03 | Objectives and scope |
| FT-DOC-04 | Existing and proposed system |
| FT-DOC-05 | Feasibility |
| FT-DOC-06 | Stakeholders and requirements |
| FT-PM-01 | Full document map |
| FT-PM-03 | Open decisions |
| FT-PM-04 | Assumptions and open questions |
| FT-PM-05 | Glossary |
