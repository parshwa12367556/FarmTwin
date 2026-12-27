# M12 Implementation Audit

## Existing state

Before this implementation, M12 had broker-status and IoT message database models, an interim SSE transport, and frontend status views. There was no Paho MQTT client, broker lifecycle, topic validation, MQTT telemetry routing, MQTT command publishing, or ESP32 firmware project.

## Implemented

- Paho MQTT 2.1.0 lifecycle and reconnect support.
- Configurable broker, TLS, credentials, QoS, keepalive and limits.
- Device-isolated topic helpers and MQTT wildcard subscription.
- Payload size, schema, message ID, timestamp and device/ topic validation.
- MQTT telemetry routing to soil, environment, GPS, water and power models.
- Heartbeat persistence into M02 heartbeat history.
- MQTT command publication through the M06 transport boundary.
- Correlated command acknowledgement processing.
- Broker status and IoT message persistence.
- Production-only HTTPS and MQTT TLS/credential guards.
- ESP32 PlatformIO firmware scaffold with TLS, watchdog, heartbeat, command subscription, ACK and local stop behavior.

## Blocked

- Real broker connection and broker ACL enforcement require external broker credentials.
- Physical ESP32, sensor wiring and actuator wiring require hardware.
- Tested broker TLS certificates and ESP32 hardware test evidence remain unavailable.
