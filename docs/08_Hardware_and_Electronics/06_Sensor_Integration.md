# Sensor Integration

| Field | Value |
|---|---|
| Document ID | PLAN-HW-06 |
| Title | Sensor Integration |
| Version | 0.2.0 |
| Status | Draft – for review |
| Date | 2026-12-21 |
| Owner | Individual Developer (Project Owner) |
| Applies to | FarmTwin – Smart Agricultural Rover |

## Revision history

| Version | Date | Author | Change |
|---|---|---|---|
| 0.1.0 | 2026-12-21 | Developer | Skeleton created |
| 0.2.0 | 2026-12-21 | Developer | Consolidated from FT-DOC-10 (DEC-014) |

## Sensor list and planned interface type (provisional)

| Sensor | Signal (provisional) | Logic level | Interface type | Note |
|---|---|---|---|---|
| Soil moisture (capacitive) | Analog | 3.3V | ADC | Requires ADC calibration; ESP32 ADC is non-linear |
| Soil pH + interface | Analog or digital | To be verified | ADC or UART/I2C | Must not expose 5V to ESP32 pins |
| DHT22 | Digital single-wire | 3.3V | GPIO | Pull-up; read interval limit |
| Rain sensor | Analog or digital | 3.3V | ADC or GPIO | Module output level to verify |
| NEO-6M GPS | UART | 3.3V | UART | Needs sky view |
| Ultrasonic | Trigger/echo | 5V modules need level shifting or divider | 2 x GPIO | Echo must not feed 5V into ESP32 |
| Tank level | Analog or digital | To be verified | ADC or GPIO | Type not selected |
| Water flow | Pulse | 5V modules need level shifting or divider | GPIO interrupt | Calibrate pulses per litre |

## Rules

- No ESP32 pin above 3.3V (HR-01). Use level shifting or a divider.
- All interface types and pins are `To be verified`; final map goes in `10_GPIO_Pin_Mapping.md`.
- Modules M04, M05, M07, M09, M10 consume these readings.

## Sources and status

- Source: FT-DOC-10. Full ID tables stay in the source until the merge is complete.
- This document is `Draft – for review`. Nothing is `Implemented` or `Tested`.
