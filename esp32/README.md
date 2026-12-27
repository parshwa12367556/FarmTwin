# FarmTwin ESP32 Firmware

Initial firmware project for the single ESP32 DevKit V1.

## State

- MQTT over TLS: implemented in software when configured.
- Wi-Fi: implemented.
- Command subscription/ACK: implemented.
- Local E-stop: implemented through a configurable `ESTOP_PIN`.
- Watchdog: implemented.
- Motor/pump driver mapping: intentionally pending verified pin/wiring data.
- Sensor interfaces: pending verified pins and sensor libraries.
- Hardware operation: blocked until an actual ESP32 and electrical design are available.

## Setup

1. Copy `include/secrets.h.example` to `include/secrets.h`.
2. Replace placeholder Wi-Fi, MQTT, device ID, and CA certificate values.
3. Build with PlatformIO:
   ```bash
   cd esp32
   pio run
   ```
4. Flash only after the electrical system is isolated and verified.

No real MQTT password or private key belongs in source control.
