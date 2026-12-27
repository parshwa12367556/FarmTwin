# M12 Security Configuration

## Backend environment

Set FT_MQTT_* values from `.env.example`. MQTT remains disabled unless `FT_MQTT_ENABLED=true`.

Production requirements:

- Broker hostname configured.
- Broker username and password configured.
- TLS enabled.
- CA certificate verification enabled.
- Optional client certificate/key pair configured consistently.
- HTTP APIs served over HTTPS.
- Broker ACL limits each ESP32 device to its own publish/subscribe subtree.

## Broker ACL example

```text
Device identity: dev-device-id
Allow publish:
  farmtwin/v1/devices/dev-device-id/telemetry
  farmtwin/v1/devices/dev-device-id/status
  farmtwin/v1/devices/dev-device-id/heartbeat
  farmtwin/v1/devices/dev-device-id/command-ack
  farmtwin/v1/devices/dev-device-id/events
Deny publish:
  farmtwin/v1/devices/+/+
Allow subscribe:
  farmtwin/v1/devices/dev-device-id/commands
Deny subscribe:
  farmtwin/v1/devices/+/+
```

The backend broker account should have read subscriptions and backend-only publish ACLs. Broker ACLs are mandatory; application checks do not replace them.
