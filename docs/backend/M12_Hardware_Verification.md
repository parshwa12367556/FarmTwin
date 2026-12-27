# M12 Hardware Verification

## Verified

- Software unit tests with mocked publish behavior.
- SQLAlchemy telemetry routing test.
- Firmware source and PlatformIO project created.

## Not verified

- Physical ESP32 Wi-Fi/MQTT connection.
- Broker TLS and mutual TLS.
- Device ACL isolation.
- Sensor readings.
- Motor and pump outputs.
- Physical E-stop.
- Watchdog under electrical load.
- MQTT command acknowledgements from hardware.

## Blockers

- External broker endpoint and credentials.
- ESP32 board and sensors.
- Verified GPIO/wiring specification.
- Safe actuator power supply and isolation.
