# M08-M22 Implementation Matrix

| Module | Backend | Frontend | Database | Verification status | Limitations |
|---|---|---|---|---|---|
| M08 Irrigation | Implemented | Operations console | Irrigation events/schedules/settings | IMPLEMENTED — software tests pass | Physical pump actuation requires M12 transport and hardware |
| M09 Water | Implemented | Operations console | Tank/flow readings and thresholds | IMPLEMENTED — software tests pass | Actual tank/flow sensor ingestion requires hardware credentials |
| M10 Power | Implemented | Operations console | Battery/solar readings and thresholds | IMPLEMENTED — software tests pass | Actual battery/solar sensors require hardware integration |
| M12 IoT/MQTT | HTTP/SSE and broker status implemented | IoT status/log view | IoT messages/broker status | PARTIALLY IMPLEMENTED | External MQTT broker, TLS credentials and physical ESP32 delivery remain blocked |
| M13 Alerts | Implemented | Alert console | Alerts/rules/notifications | IMPLEMENTED — software tests pass | Email/SMS/webhook delivery require external providers |
| M14 Analytics | Implemented rebuild and aggregate APIs | Analytics panel | Telemetry aggregates/retention | IMPLEMENTED — software tests pass | Automated scheduler/large-scale aggregation remains a deployment integration |
| M15 Reports | JSON/CSV/PDF generation | Reports panel and download | Report jobs | IMPLEMENTED — software tests pass | PDF uses a simple text PDF; full report templates remain optional |
| M16 Settings | Implemented | Settings panel | System/user settings | IMPLEMENTED — software tests pass | Some settings require backend restart/reconfiguration |
| M17 Safety | Implemented | Safety fault panel | Safety faults and alert links | IMPLEMENTED — software tests pass | Physical E-stop hardware confirmation remains required |
| M18 Integration | Implemented status/self-test | Integration panel | Database/API status | IMPLEMENTED — software tests pass | Hardware/link tests remain external |
| M19 Crop analysis | Rule-engine record workflow | AI console | AI inference records | PARTIALLY IMPLEMENTED | Trained crop model/dataset not supplied |
| M20 Pest/disease | Rule-engine record workflow | AI console | AI inference records | PARTIALLY IMPLEMENTED | Trained vision model/dataset not supplied |
| M21 Nutrient analysis | Rule-engine record workflow | AI console | AI inference records | PARTIALLY IMPLEMENTED | Trained nutrient model/dataset not supplied |
| M22 Agricultural advisory | Advisory creation/listing | AI console | AI advisory records | IMPLEMENTED — software workflow passes | Review and agronomic model validation require domain expert/hardware context |
