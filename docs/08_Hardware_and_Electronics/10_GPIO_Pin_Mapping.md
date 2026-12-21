# GPIO Pin Mapping

| Field | Value |
|---|---|
| Document ID | PLAN-HW-10 |
| Title | GPIO Pin Mapping |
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

## GPIO mapping (provisional interface plan)

**No GPIO number is assigned in this document.** Exact pins are fixed in FT-DOC-30 after board and part selection.

| Device | Signal type (provisional) | Interface on ESP32 (type) | Note |
|---|---|---|---|
| Soil moisture | Analog | ADC | ADC calibration needed |
| Soil pH | Analog or digital | ADC or UART/I2C | Level to verify |
| DHT22 | Digital single-wire | GPIO | Pull-up |
| Rain sensor | Analog or digital | ADC or GPIO | Level to verify |
| NEO-6M GPS | UART | UART | TX/RX pins |
| Ultrasonic | Trigger/echo | 2 x GPIO | 5V echo needs level shifting or divider |
| Tank level | Analog or digital | ADC or GPIO | Type not selected |
| Water flow | Pulse | GPIO interrupt | Level shifting if 5V |
| BTS7960 x 2 | PWM + direction | PWM + GPIO | 2 drivers for 4 motors |
| Pump driver | ON/OFF | GPIO via module | Flyback protection |
| Battery sense | Analog via divider | ADC | Divider <= 3.3V |
| E-stop sense (optional) | Digital input | GPIO if present | E-stop must cut power in hardware, not only signal ESP32 |

Rules: 3.3V limit on every pin (HR-01); avoid strapping pins and input-only pins where output is needed; record every pin and its conflict check in FT-DOC-30. Status: To be verified.

## Sources and status

- Source: FT-DOC-10. Full ID tables stay in the source until the merge is complete.
- This document is `Draft – for review`. Nothing is `Implemented` or `Tested`.
