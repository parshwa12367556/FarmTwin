# M12 ESP32 Integration Guide

The firmware project is at `esp32/`.

## Setup

1. Copy `esp32/include/secrets.h.example` to `esp32/include/secrets.h`.
2. Configure Wi-Fi, broker, CA certificate and unique device ID.
3. Confirm broker ACL for the unique device ID.
4. Build with PlatformIO.
5. Verify electrical isolation and local emergency stop before flashing any actuator wiring.

## Pin configuration

All actuator GPIO macros default to `-1` and must not be assumed. The actual board, sensor pins and drivers require hardware verification.

## Safety

- Local E-stop must stop motors and pump without MQTT or backend connectivity.
- Communication loss stops actuators in firmware.
- Invalid and expired commands are rejected.
- Duplicate command IDs are rejected.
- Hardware driver implementation remains pending verified wiring.
