# FT-DOC-03 – Objectives and Scope

| Field | Value |
|---|---|
| Document ID | FT-DOC-03 |
| Title | Objectives and Scope |
| Version | 0.4.0 |
| Status | Draft – for review |
| Date | 2026-12-21 |
| Owner | Individual Developer (Project Owner) |
| Applies to | FarmTwin – Smart Agricultural Rover |

## Revision history

| Version | Date | Author | Change |
|---|---|---|---|
| 0.1.0 | 2026-12-21 | Developer | Initial draft (Batch 1) |
| 0.2.0 | 2026-12-21 | Developer | Added OBJ-15 and security scope (owner security addendum) |
| 0.3.0 | 2026-12-21 | Developer | Recorded ADR-001: SQLite only as the database |
| 0.4.0 | 2026-12-21 | Developer | Updated frontend scope to Next.js, React, TypeScript, CSS per ADR-001 |

## 1. Purpose

This document states the project goal, measurable objectives and the scope boundary. Detailed exclusion and assumption lists are in FT-DOC-08 (Batch 2).

## 2. Vision

A low-cost field rover that makes soil, crop and machine state visible in one place, supports safe automated irrigation, and gives crop advice that is honest about what AI can and cannot confirm.

## 3. Objectives

| ID | Objective | Success measure | Verification method | Module(s) | Label |
|---|---|---|---|---|---|
| OBJ-01 | Monitor soil moisture and pH at a chosen location. | Latest values and history appear in the dashboard for a registered device. | M04 acceptance test with simulator, then hardware. | M04 | Approved baseline |
| OBJ-02 | Monitor air temperature, humidity and rain. | Live values and threshold alerts work. | M05 acceptance test. | M05 | Approved baseline |
| OBJ-03 | Control rover movement safely from the dashboard. | Move and stop commands are acknowledged; obstacle stops movement; timeout stops movement. | M06/M17 tests. | M06, M17 | Approved baseline |
| OBJ-04 | Show GPS position and track on a map. | Position and track appear on Leaflet with accuracy note. | M07 test outdoors. | M07 | Approved baseline |
| OBJ-05 | Run threshold and manual irrigation with limits. | Pump starts and stops on rule, never runs dry, stops on timeout. | M08/M09 tests. | M08, M09 | Approved baseline |
| OBJ-06 | Monitor battery and solar state and protect the battery. | Low-battery event cuts actuators and raises an alert. | M10/M17 tests. | M10 | Approved baseline |
| OBJ-07 | Provide a real-time 3D Digital Twin. | Twin reflects telemetry, commands, ACK and alert state within a stated delay. | FT-DOC-55 tests. | M11 | Approved baseline |
| OBJ-08 | Identify crop disease from a leaf image with confidence. | Returns class, confidence, abstain option and limitation text. | FT-DOC-54 tests. | M19 | Approved baseline |
| OBJ-09 | Identify pests from an image and assign a risk level. | Returns detections with confidence or abstains. | FT-DOC-54 tests. | M20 | Approved baseline |
| OBJ-10 | Identify nutrient deficiency from an image. | Returns class with confidence or abstains. | FT-DOC-54 tests. | M21 | Approved baseline |
| OBJ-11 | Recommend fertilizer from soil test data, crop and growth stage. | Rejects requests without soil data; output traces to a rule set. | M21 acceptance test. | M21 | Approved baseline |
| OBJ-12 | Provide sourced pest and disease management advice. | Each advice item shows its source and verification status; no pesticide dose from image input. | M22 acceptance test. | M22 | Approved baseline |
| OBJ-13 | Use one communication and data flow for simulated and real telemetry. | Simulator and firmware use the same schema; swapping the source needs no dashboard change. | Integration tests. | M12, M18 | Proposed design |
| OBJ-14 | Deliver complete, traceable documentation. | All 69 documents exist, IDs are consistent, diagrams match text. | Documentation review per batch. | — | Approved baseline |
| OBJ-15 | Build security into every module as a mandatory acceptance requirement. | Applicable security controls are implemented with security tests and recorded evidence; no open critical or high finding before release acceptance. | Security control register, `15_SECURITY_TEST_PLAN.md`, acceptance criteria SAC-01..SAC-12. | All | Approved baseline |

## 4. In scope

| Area | In scope | Label |
|---|---|---|
| Frontend | Responsive dashboard with Next.js, React, TypeScript, CSS; Chart.js, Three.js, Leaflet | Approved baseline |
| Backend | Python, FastAPI, SQLAlchemy ORM, SQLite only (ADR-001); controlled migrations | Approved baseline |
| Large files | AI images and model artifacts in protected filesystem storage, with metadata and references in SQLite | Approved baseline |
| IoT communication | MQTT with Mosquitto, Paho-MQTT, WebSocket live updates | Approved baseline |
| Firmware design | ESP32 DevKit V1, Arduino framework (documented, not built) | Approved baseline |
| Sensors (proposed) | Soil moisture, pH, DHT22, rain, GPS, ultrasonic, tank level, flow | Proposed design |
| Actuators (proposed) | Movement motors, pump and nozzles | Proposed design |
| Power (proposed) | 12V battery, solar panel, charge controller, converters, protection | Proposed design |
| Crops | Seven crops listed in FT-DOC-01 | Approved baseline |
| AI | Five workstreams: disease, pest, deficiency, fertilizer, advisory | Approved baseline |
| Digital Twin | 3D rover view synchronized to state | Approved baseline |
| Data | Storage of telemetry, commands, alerts, AI results, users, devices | Approved baseline |
| Simulation | Software telemetry simulator before hardware | Proposed design |
| Documentation | 69 documents plus management documents | Approved baseline |
| Security | Security-by-design baseline (SEC-001..SEC-300 plus SEC-301..SEC-360), threat model, security tests with evidence, register updated per module | Approved baseline |

## 5. Out of scope (high level)

Full detail and reasons are in FT-DOC-08 (Batch 2).

- Automatic chemical mixing or spraying.
- Autonomous path planning and navigation.
- Wheel odometry and precise position estimation (not assumed).
- Multi-rover fleet management.
- Mobile app (the dashboard is responsive web only).
- Yield, price or market prediction.
- Cloud hosting as a requirement (local first; DEC-003, DEC-009).

## 6. Scope boundary by phase

| Stage | In scope | Not yet in scope |
|---|---|---|
| PH-01 (now) | Documentation, registers, folder structure | Code, hardware |
| PH-02–03 | Static frontend shell, backend skeleton, database | AI |
| PH-04–10 | Simulated telemetry, control, irrigation logic, Digital Twin, alerts | Real hardware, trained AI models |
| PH-11–12 | Dataset preparation and training on Colab | Hardware integration |
| PH-13–14 | AI integration, hardware bring-up, final tests | New features |

## 7. Traceability summary

| Objective | Requirement source | Module | Phase |
|---|---|---|---|
| OBJ-01, OBJ-02 | FT-DOC-07 (Batch 2) | M04, M05 | PH-05 |
| OBJ-03, OBJ-04 | FT-DOC-07 | M06, M07 | PH-06 |
| OBJ-05, OBJ-06 | FT-DOC-07 | M08, M09, M10 | PH-07 |
| OBJ-07 | FT-DOC-07 | M11 | PH-09 |
| OBJ-08–OBJ-12 | FT-DOC-07; FT-DOC-36..43 | M19–M22 | PH-11–PH-13 |
| OBJ-13 | FT-DOC-12, FT-DOC-25 | M12, M18 | PH-08 |
| OBJ-14 | FT-PM-02 | — | All |
| OBJ-15 | `15_Security_and_Privacy/` (`00_SECURITY_FRAMEWORK_BASELINE.md`, `02_FARMTWIN_SECURITY_REQUIREMENTS.md`, `15_SECURITY_TEST_PLAN.md`) | All | All |

## 8. Definition of project success

The project succeeds when, at PH-14:

1. A registered device (simulator or real rover) sends telemetry through MQTT and the dashboard shows it live.
2. Commands reach the device and are marked only on ACK.
3. Safety rules (obstacle stop, timeout stop, low-battery stop, E-stop no auto-resume) pass their tests.
4. The Digital Twin shows state changes correctly.
5. AI results show confidence and abstain as required, with measured evaluation results from real training runs (not estimates).
6. The documentation set is complete and consistent.
7. Every applicable security control is verified with evidence, or is not applicable with a written reason, or has approved risk acceptance. No production deployment happens without owner approval.
