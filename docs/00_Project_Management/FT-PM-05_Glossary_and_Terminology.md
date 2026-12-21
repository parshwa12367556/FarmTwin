# FT-PM-05 – Glossary and Terminology

| Field | Value |
|---|---|
| Document ID | FT-PM-05 |
| Title | Glossary and Terminology |
| Version | 0.1.0 |
| Status | Draft – for review |
| Date | 2026-12-21 |
| Owner | Individual Developer (Project Owner) |
| Applies to | All FarmTwin documents |

## Revision history

| Version | Date | Author | Change |
|---|---|---|---|
| 0.1.0 | 2026-12-21 | Developer | Initial draft (Batch 1) |

## 1. Purpose

This glossary fixes the meaning of each term used in FarmTwin. Use these terms exactly. If a new term is needed, add it here first.

## 2. Project terms

| Term | Meaning |
|---|---|
| FarmTwin | The complete project: the agricultural rover, the firmware, the backend, the web dashboard, the AI services and the 3D Digital Twin. |
| Rover | The physical four-wheel vehicle with motors, sensors, pump and solar panel. |
| Device | A registered rover in the system. A device has a device ID and a secret. |
| Telemetry | A time-stamped data message from a device (or the simulator) with sensor values. |
| Simulated telemetry | Telemetry produced by a software simulator. It is not a physical measurement. |
| Physical measurement | A value read from a real sensor on real hardware. |
| Command | An instruction sent from the backend or dashboard to a device, for example `move_forward`. |
| Acknowledgement (ACK) | A message from the device that confirms a command was received and executed. A command without an ACK is `sent`, not `done`. |
| Command timeout | A time limit after which a command without an ACK is marked failed. |
| Digital Twin | A live Three.js 3D model of the rover that mirrors its reported state. It reflects reported data; it does not measure the field. |
| Dashboard | The responsive web interface for monitoring and control. |
| Sensor snapshot | The latest known value of each sensor for a device. |
| Threshold alert | An alert raised when a value crosses a configured limit. |
| Digital Twin sync | The process that updates the 3D model from live telemetry and state events. |
| Estimated movement | Movement inferred from a command or model, such as "motor command sent". It is not a position measurement. |
| Measured movement | Position from GPS or another sensor. GPS has its own error and drift. |
| Odometry | Position change computed from wheel rotation. FarmTwin does not assume wheel odometry until wheels and encoders are fitted and validated. |
| Fallback | A safe default state or message when a normal path fails. |
| Abstain | The AI system returns "I cannot answer with enough confidence" instead of a class. |

## 3. Agricultural terms

| Term | Meaning |
|---|---|
| Crop | One of the seven crops in scope: CR-SC, CR-PD, CR-GN, CR-TU, CR-CH, CR-JW, CR-TB. |
| Growth stage | The named development stage of a crop (for example seedling or vegetative). Exact stages are an open question (OQ-002). |
| Soil moisture | The water content of soil as read by the capacitive sensor. It is a relative value that needs calibration. |
| pH | Soil acidity or alkalinity. |
| EC | Electrical conductivity of soil, a rough indicator of soluble salts. Accepted only if the selected sensor supports it (OQ-003). |
| N-P-K | Nitrogen, phosphorus and potassium. The main soil nutrients for fertilizer advice. |
| Soil test data | A structured set of soil measurements, such as pH, N-P-K, from a test or a sensor. |
| Nutrient deficiency | A crop condition caused by a lack of a nutrient, often shown by leaf colour or pattern changes. |
| Pest | An insect or other organism that damages the crop. |
| Disease | A crop condition caused by a pathogen, for example a fungus. |
| Advisory | Written management guidance from verified agricultural sources. |
| Agronomic diagnosis | A confirmed diagnosis by a qualified person. FarmTwin AI output is never called this. |
| Fertilizer recommendation | A suggested nutrient plan based on soil test data, crop and growth stage. It never comes from crop name alone. |
| Threshold irrigation | Irrigation started when soil moisture is below a set value and stopped at a second value, with time and level limits. |
| Interlock | A rule that blocks an action unless a safe condition is true, for example pump off when the tank is empty. |

## 4. Technical terms

| Term | Meaning |
|---|---|
| ESP32 DevKit V1 | The approved microcontroller board. Its GPIO pins are 3.3V logic and are not 5V tolerant. |
| GPIO | A general-purpose input/output pin on the ESP32. The GPIO map is provisional until FT-DOC-30 is approved. |
| Firmware | The Arduino-framework program on the ESP32. |
| MQTT | A publish/subscribe messaging protocol used for device telemetry and commands. |
| Mosquitto | The MQTT broker. |
| Topic | A named MQTT channel, for example `farmtwin/devices/{device_id}/telemetry`. |
| QoS | MQTT quality of service level (0, 1 or 2). |
| Broker | The server that receives MQTT messages and forwards them to subscribers. |
| WebSocket | A two-way connection between the browser and FastAPI for live updates. |
| FastAPI | The approved Python backend framework. |
| SQLAlchemy | The approved Python database toolkit. |
| SQLite | The approved first database. |
| JWT | JSON Web Token, used to identify a logged-in user. |
| API | The backend HTTP interface used by the dashboard and AI services. |
| Digital Twin model | The Three.js scene graph that represents the rover. |
| Three.js | WebGL 3D library used by the Digital Twin. |
| Leaflet | Web map library used for GPS tracking. |
| Chart.js | Chart library used for dashboard graphs. |
| Colab | Google Colab, used for heavy AI training. |
| MobileNetV3 | A small image classification network. Candidate for disease and deficiency tasks. |
| YOLOv8n | A small object detection model. Candidate for pest detection. |
| Random Forest / XGBoost | Tree-based models. Candidates for structured soil and nutrient data. |
| Confidence | The model's own score for a prediction. High confidence is not proof of correctness. |
| Uncertainty | How unsure the prediction is. Low confidence triggers abstain. |
| Data leakage | A training error where test data or near-duplicate images appear in the training set. |
| Class imbalance | A dataset where some classes have far more samples than others. |

## 5. Safety terms

| Term | Meaning |
|---|---|
| Emergency stop | A physical latching control that removes actuator power and does not auto-resume. |
| Actuator | A motor or pump. |
| Master battery disconnect | A physical switch that disconnects the battery from the whole system. |
| Low-battery protection | Logic and hardware that stops motors and pump before the battery is damaged. |
| Obstacle stop | Movement stops when the ultrasonic sensor detects an object within the set distance. |
| Command timeout stop | Movement and pump stop when no valid command or heartbeat arrives within the time limit. |

## 6. Documentation labels

See FT-PM-02, Section 8: `Approved baseline`, `Proposed design`, `Assumption`, `Pending decision`, `To be verified`, `Implemented`, `Tested`.
