# FarmTwin – Initial Threat Model

| Field | Value |
|---|---|
| Document ID | SEC-TM |
| Title | Initial Threat Model |
| Version | 0.1.0 |
| Status | Draft – for review |
| Date | 2026-12-21 |
| Owner | Individual Developer (Project Owner) |
| Applies to | FarmTwin – Smart Agricultural Rover |

## Revision history

| Version | Date | Author | Change |
|---|---|---|---|
| 0.1.0 | 2026-12-21 | Developer | Initial draft (security addendum, Batch 1 integration) |

## 1. Purpose and status

This is the initial threat model for FarmTwin. It covers the dashboard, backend, AI service, MQTT link, ESP32 firmware, hardware safety, the Digital Twin and data privacy. This is a Stage A planning document. **No control is implemented or verified.** Ratings are qualitative proposals, not measured values. Update this model when a module, component or deployment changes.

## 2. Assets

| ID | Asset | Why it matters |
|---|---|---|
| A-01 | Rover movement and pump control | Unsafe action can injure people, damage crops or flood an area |
| A-02 | Device credentials and broker access | A stolen credential can spoof readings or send commands |
| A-03 | User accounts and roles | Account takeover gives control of the rover |
| A-04 | Telemetry history (soil, weather, water, power, GPS) | Wrong data leads to wrong farm decisions |
| A-05 | Command log and safety log | Evidence for faults and incidents |
| A-06 | Uploaded crop images | Privacy and integrity of AI input |
| A-07 | AI model files, thresholds and knowledge base | Changed models or advice can mislead users |
| A-08 | Datasets and licences | Legal compliance and honest evaluation |
| A-09 | Farm location and GPS track | Sensitive location data |
| A-10 | SQLite database and backups | Loss or leak of all history and accounts |
| A-11 | Secrets: env file, broker password file, tokens | Access to every part of the system |
| A-12 | Firmware image and configuration | Tampered firmware bypasses every software control |
| A-13 | Emergency stop and electrical protection | Last line of defence for physical safety |
| A-14 | Documentation and certificate records | Traceability and honest claims |

## 3. Sensitive data classification

| Class | Data | Handling rule |
|---|---|---|
| Secret | Passwords hashes, tokens, device secrets, broker passwords, env file, private keys | Never in logs, documents, frontend or git; ignored env file only |
| Personal | Usernames, roles (no email or phone planned) | Access limited; delete on admin request |
| Sensitive operational | GPS track, farm coordinates, device IDs, command and safety logs | Role and device permission check; not public |
| User content | Crop images | Validated upload; authenticated access; metadata stripped where possible |
| Internal | Telemetry history, AI results, alerts | Authenticated access only; export with source label |
| Public | Framework standard names, public docs | No secrets or real farm data |

## 4. Trust boundaries

```mermaid
flowchart LR
    subgraph TB1["TB-01 Browser zone (untrusted input)"]
        BR["Browser: dashboard, Twin, map"]
    end
    subgraph TB2["TB-02 Backend zone (trusted code, local)"]
        API["C-API + C-AUTH"]
        SVC["C-CMD, C-SAFE, C-IRR, C-INGEST, C-ALERT, C-STATE, C-WS"]
        DB[("C-DB SQLite")]
    end
    subgraph TB3["TB-03 AI service zone (local)"]
        AI["C-AISERV, C-FERT, C-KB, C-MODELS"]
        MF[("Model files + KB")]
    end
    subgraph TB4["TB-04 Broker zone"]
        BRK["C-BROKER Mosquitto"]
    end
    subgraph TB5["TB-05 Device zone (physical world)"]
        FW["C-FW ESP32 firmware"]
        HW["Sensors, motors, pump, E-stop"]
    end
    subgraph TB6["TB-06 Development and supply chain"]
        DEV["Developer laptop, git repo, dependencies, Colab, datasets"]
    end
    BR -->|"TB-01 / I-REST, I-WS"| API
    API --> SVC
    SVC --> DB
    API -->|"TB-03 / I-AI HTTP"| AI
    AI --> MF
    SVC -->|"TB-04 / I-MQTT"| BRK
    BRK -->|"TB-05 / I-MQTT, authenticates device"| FW
    FW --> HW
    DEV -.->|"TB-06 supplies code, models, secrets"| API
    DEV -.-> AI
```

Figure SEC-TM-1: Trust boundaries. Source: `diagrams/SEC-TM_Fig-1.mmd`.

| ID | Boundary | Data crossing | Main risk |
|---|---|---|---|
| TB-01 | User device ↔ backend | Credentials, commands, uploads, images, settings | Theft, forgery, injection, replay |
| TB-02 | Backend internal | Services, database | Logic errors bypassing checks |
| TB-03 | Backend ↔ AI service | Images, structured input, predictions | Untrusted input and output; model tampering |
| TB-04 | Backend/device ↔ broker | Telemetry, commands, ACK, events | Spoofing, unauthorized topic use, flood |
| TB-05 | Device ↔ physical world | Sensor signals, motor and pump power | Unsafe actuation, electrical fault, bypass |
| TB-06 | Supply chain and dev | Code, packages, datasets, model files, secrets | Poisoned data, vulnerable package, leaked secret |

## 5. Attack surface

| ID | Surface | Entry point | Exposure |
|---|---|---|---|
| AS-01 | Login endpoint | REST POST login | Any network client that can reach the backend |
| AS-02 | REST API routes | All module endpoints | Authenticated users; role gaps allow abuse |
| AS-03 | Image and input upload | AI routes | File content, filenames, structured fields |
| AS-04 | WebSocket | `/ws` | Unauthenticated connect attempt, event spoofing, flood |
| AS-05 | MQTT topics | `farmtwin/v1/{device_id}/#` | Any client with or without credentials |
| AS-06 | Command topic on device | `cmd` subscription | Replayed, expired or malformed commands |
| AS-07 | Broker management | Port 1883 or TLS port, config, password file | Weak config, anonymous access |
| AS-08 | Firmware | ESP32 code, Wi-Fi link, flash | Rogue commands, link loss, firmware replacement |
| AS-09 | Physical hardware | E-stop, chassis, probes, exposed wiring, USB | Bypass, short circuit, 5V into 3.3V pins |
| AS-10 | AI service | Localhost HTTP 8001, model folder | Unauthorized local call, swapped model file |
| AS-11 | Dependencies and repo | pip packages, frontend libraries, git history | Vulnerable package, leaked secret |
| AS-12 | Sensors | Ultrasonic, soil, tank, rain inputs | Manipulated or out-of-range values from noise or spoofing |
| AS-13 | Logs and database file | Local files | Secret leak, data exposure, loss |

## 6. Threats

Risk is a qualitative mix of likelihood and impact: High, Medium, Low. `Controls` lists the FarmTwin controls that address the threat. Baseline controls SEC-001..SEC-300 are added in the register when the checklist arrives. All statuses are `NOT STARTED`.

| ID | Threat | STRIDE | Boundary / asset | Likelihood | Impact | Risk | Controls |
|---|---|---|---|---|---|---|---|
| THR-01 | Weak or stolen password gives account control | Spoofing | TB-01 / A-03 | Medium | High | High | SEC-301, SEC-302, SEC-306, SEC-307 |
| THR-02 | Viewer or operator bypasses the UI and calls admin APIs | Elevation | TB-01 / A-01, A-03 | Medium | High | High | SEC-303, SEC-304, SEC-332, SEC-333 |
| THR-03 | Token leaks through logs, URLs or shared device | Information disclosure | TB-01 / A-11 | Medium | High | High | SEC-302, SEC-352 |
| THR-04 | Unauthorized user sends movement or pump command | Tampering | TB-01, TB-04 / A-01 | Medium | High | High | SEC-303, SEC-304, SEC-345 |
| THR-05 | Replayed command runs a second move or pump cycle | Tampering, Replay | TB-04 / A-01 | Medium | High | High | SEC-312, SEC-329 |
| THR-06 | Rogue device or simulator publishes fake telemetry or claims `measured` | Spoofing | TB-04 / A-02, A-04 | Medium | High | High | SEC-308, SEC-309, SEC-343, SEC-344 |
| THR-07 | One device subscribes to another device's commands or publishes to its topic | Spoofing, Information disclosure | TB-04 / A-02 | Medium | High | High | SEC-308, SEC-309, SEC-316 |
| THR-08 | Broker allows anonymous or weak access | Spoofing | TB-04 / A-02 | Medium | High | High | SEC-308, SEC-313 |
| THR-09 | Flood of large or many MQTT messages overloads backend | DoS | TB-04 / A-01 | Medium | Medium | Medium | SEC-311, SEC-353 |
| THR-10 | Out-of-range or wrong sensor values cause wrong irrigation decision | Tampering, Integrity | TB-04, TB-05 / A-04 | Medium | High | High | SEC-311, FR-M04-04, FR-M05-04, FR-M08-03 |
| THR-11 | Malicious file uploaded as crop image (fake type, path traversal, overlarge file) | Tampering | TB-01 / A-06 | Medium | Medium | Medium | SEC-335, SEC-341 |
| THR-12 | Image content or model label injects script into dashboard | Tampering | TB-01, TB-03 / A-06, A-07 | Low | High | Medium | SEC-336 |
| THR-13 | Model file swapped or unregistered version loaded | Tampering | TB-03, TB-06 / A-07 | Low | High | Medium | SEC-337, SEC-339 |
| THR-14 | Dataset licence breach or test data leaked into training | Integrity, Legal | TB-06 / A-08 | Medium | Medium | Medium | SEC-338 |
| THR-15 | AI advice treated as a chemical prescription | Safety, Integrity | TB-01, TB-03 / A-07 | Medium | High | High | SEC-340, FR-M22-04, FR-M22-05 |
| THR-16 | Displayed Twin state changed by client-side edit or forged event | Tampering | TB-01 / A-01, A-04 | Medium | Medium | Medium | SEC-342, SEC-333 |
| THR-17 | Simulator silently controls real rover actuators | Elevation, Safety | TB-04, TB-05 / A-01, A-02 | Low | High | High | SEC-343, SEC-344 |
| THR-18 | SQL injection or IDOR reads or changes other data | Tampering, Information disclosure | TB-02 / A-03, A-04 | Medium | High | High | SEC-325, SEC-327, SEC-328 |
| THR-19 | Secret committed to repo or placed in frontend code | Information disclosure | TB-06 / A-11 | Medium | High | High | SEC-314, SEC-317, SEC-355 |
| THR-20 | Link loss or timeout leaves motors or pump running | Safety | TB-05 / A-01 | Medium | High | High | SEC-315, SEC-319, SEC-321 |
| THR-21 | Emergency stop bypassed or motion resumes by itself | Safety | TB-05 / A-13 | Low | High | High | SEC-320, SEC-322, HR-02, HR-08 |
| THR-22 | Wrong voltage (5V into a 3.3V ESP32 pin), short circuit or overcurrent damages the board or starts a fire | Safety, Tampering | TB-05 / A-12, A-13 | Medium | High | High | SEC-320, HR-01, HR-04, FT-DOC-31 |
| THR-23 | GPS track or crop images read by an unauthorized or public path | Information disclosure | TB-01, TB-02 / A-09, A-06 | Medium | Medium | Medium | SEC-327, SEC-341, SEC-347, SEC-348 |
| THR-24 | Vulnerable or tampered dependency in backend or frontend | Tampering, Supply chain | TB-06 / A-11 | Medium | Medium | Medium | SEC-356, SEC-359 |
| THR-25 | Database file or backup copied, lost or corrupted | Information disclosure, Loss | TB-02 / A-10 | Low | High | Medium | SEC-330, SEC-358, SEC-354 |
| THR-26 | Logs reveal secrets or tokens | Information disclosure | TB-02 / A-11 | Medium | Medium | Medium | SEC-352, SEC-314 |

## 7. Risk summary

| Risk level | Threat IDs | Handling |
|---|---|---|
| High | THR-01, 02, 03, 04, 05, 06, 07, 08, 10, 15, 17, 18, 19, 20, 21, 22 | Must controls before the related feature is accepted |
| Medium | THR-09, 11, 12, 13, 14, 16, 23, 24, 25, 26 | Should controls; tests in Stage C and D |
| Low | None at this time | Reassess after checklist mapping |

## 8. Out of scope for this model

- Cloud hosting, multi-tenant use, payments, GraphQL and native mobile apps (not in the initial release).
- Remote OTA firmware update (EXC-13). Firmware changes are by cable.
- Physical attack with tools or deliberate destruction of the rover.
- Chemical spraying hardware (does not exist in FarmTwin).

## 9. Review triggers

Revisit this model when: the checklist mapping is added; a new module, endpoint, topic or device is added; the broker is exposed on a network or cloud; hardware is selected; firmware is written; AI models are trained or swapped.

## 10. Open items

| Ref | Item |
|---|---|
| BLK-01 | Baseline controls SEC-001..SEC-300 not yet mapped |
| DEC-013 | Tool set for dynamic and static checks |
| OQ-007 | Emergency stop wiring method |
