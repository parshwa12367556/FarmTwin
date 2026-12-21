# FT-DOC-04 – Existing System and Proposed System

| Field | Value |
|---|---|
| Document ID | FT-DOC-04 |
| Title | Existing System and Proposed System |
| Version | 0.1.0 |
| Status | Draft – for review |
| Date | 2026-12-21 |
| Owner | Individual Developer (Project Owner) |
| Applies to | FarmTwin – Smart Agricultural Rover |

## Revision history

| Version | Date | Author | Change |
|---|---|---|---|
| 0.1.0 | 2026-12-21 | Developer | Initial draft (Batch 1) |

## 1. Purpose

This document compares current ways to monitor crops and support field decisions with the proposed FarmTwin system. It describes existing approaches in general terms. It makes no claims about the price or accuracy of any named product.

## 2. Existing system (typical practice today)

| ID | Existing approach | How it works | Main limits |
|---|---|---|---|
| EX-01 | Manual field scouting | Farmer walks the field and checks leaves and soil by hand. | Slow, subjective, no continuous record, easy to miss early problems. |
| EX-02 | Fixed weather or soil station | Sensors are fixed at one point and send data to a display or app. | One point only; cannot move to inspect a crop area; no actuation. |
| EX-03 | Timer-based irrigation | Pump runs on a set schedule. | No link to soil moisture; over- or under-watering; no tank or dry-run protection. |
| EX-04 | Phone plant-disease apps | User uploads a photo; an app returns a likely class. | Often one crop or a few diseases; confidence and limits are often hidden; no link to field data or advisory source. |
| EX-05 | Drone crop imaging | Aerial images cover a wide area. | High cost and skill need; not a low-cost ground-level tool; limited soil contact. |
| EX-06 | Commercial smart-farm platforms | Combine sensors, gateways and cloud dashboards. | Cost, vendor lock-in, often closed data; more than an individual academic project needs. |
| EX-07 | Separate tools for movement, sensors and AI | Each task uses a different app. | No shared data or safety logic; hard to demonstrate one integrated system. |

## 3. Proposed system (FarmTwin)

FarmTwin is one integrated system:

- **Moves to the crop area** with a four-wheel rover, under dashboard control, with obstacle stop and timeout stop.
- **Measures** soil moisture, soil pH, air temperature, humidity, rain, tank level, flow, battery and GPS.
- **Irrigates** on threshold rules with tank, time and dry-run interlocks.
- **Generates power** from a solar panel and monitors battery state.
- **Screens crops with AI**: disease, pest, nutrient deficiency, with confidence and abstain.
- **Advises**: fertilizer from soil test data, crop and growth stage; pest and disease management from verified sources.
- **Shows a live 3D Digital Twin** and a responsive dashboard.
- **Keeps safety first**: physical E-stop, fuses, low-battery stop, no automatic chemical spraying.

## 4. Comparison table

| Capability | Manual scouting (EX-01) | Fixed station (EX-02) | Timer irrigation (EX-03) | Plant app (EX-04) | Drone (EX-05) | FarmTwin (proposed) |
|---|---|---|---|---|---|---|
| Moves to crop location | Yes (by person) | No | No | No | Yes (air) | Yes (rover) |
| Continuous data record | No | Yes | No | No | Limited | Yes |
| Soil moisture sensor | By hand | Yes | No | No | No | Yes |
| Threshold irrigation | No | Rarely | No | No | No | Yes |
| Tank and flow safety | No | No | No | No | No | Yes |
| Obstacle stop and E-stop | No | No | No | No | No | Yes |
| Photo-based AI screening | No | No | No | Yes | Yes | Yes |
| Shows confidence and abstain | No | — | — | Often hidden | Often hidden | Yes |
| Soil-based fertilizer advice | No | No | No | No | No | Yes |
| Sourced advisory | No | No | No | Rarely | Rarely | Yes |
| Live 3D Digital Twin | No | No | No | No | No | Yes |
| Cost class | Low | Medium | Low | Low | High | Low–medium (to be verified, FT-DOC-62) |
| Open, documented stack | — | — | — | Closed, mostly | Closed, mostly | Yes |

## 5. How FarmTwin addresses each existing limit

| Existing limit | FarmTwin design choice | Module |
|---|---|---|
| One measurement point | Mobile rover with a defined observation point per run. | M06, M02 |
| No link between data and action | Shared database; thresholds drive irrigation and alerts. | M08, M13, M16 |
| No safety for automated water | Tank level, flow and run-time limits; interlocks; timeout stop. | M09, M17 |
| Hidden AI confidence | Every AI output has confidence and an abstain path. | M19–M21 |
| Advice without traceability | Advisory items must reference a verified source document. | M22 |
| No single view | Dashboard and live Digital Twin use the same live state. | M03, M11 |

## 6. What is new in FarmTwin

1. **Integration.** One MQTT data path feeds the dashboard, the database, alerts and the Digital Twin for both simulated and real telemetry.
2. **Simulation-first development.** The whole flow is built and tested before hardware is purchased.
3. **Explicit labels.** The system shows whether data is measured or simulated, and whether a command is sent or acknowledged.
4. **Safety interlocks in firmware and backend.** A stop condition does not depend only on the network.
5. **Honest AI.** Confidence, uncertainty and abstain are part of the result, not an add-on.

## 7. Limitations of the proposed system

| Limit | Reason | Mitigation |
|---|---|---|
| One rover, one field at a time | Scope | Single-device design; device table supports more later. |
| Low-cost sensors need calibration | Sensor behaviour | Calibration plan FT-DOC-34; show confidence and calibration date. |
| AI is a screening aid, not a diagnosis | Model limits and limited datasets | Confidence, abstain, limitation text, human confirmation. |
| GPS has error and drift | Module type | Show accuracy; do not promise precise position (FT-DOC-13). |
| No chemical actuation | Safety rule | Advisory is text only. |

## 8. Decision points

- Existing systems are described for context only. No benchmark figures are claimed.
- Any product names or figures added later must be cited and marked `To be verified`.
