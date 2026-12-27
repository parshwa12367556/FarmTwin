# M12 Topic and Message Specification

## Topics

- `farmtwin/v1/devices/{device_id}/telemetry`
- `farmtwin/v1/devices/{device_id}/status`
- `farmtwin/v1/devices/{device_id}/commands`
- `farmtwin/v1/devices/{device_id}/command-ack`
- `farmtwin/v1/devices/{device_id}/events`
- `farmtwin/v1/devices/{device_id}/heartbeat`

## Inbound telemetry envelope

```json
{
  "schema_version": "1",
  "device_id": "dev-example",
  "msg_id": "telemetry-0001",
  "ts": "2026-12-27T09:30:00Z",
  "readings": {}
}
```

The backend verifies topic/device identity, schema version, message ID, timestamp timezone/skew, payload size and valid measurement ranges.

## Command envelope

```json
{
  "schema_version": "1",
  "command_id": "cmd-example-0001",
  "device_id": "dev-example",
  "action": "stop",
  "issued_at": "2026-12-27T09:30:00Z",
  "expires_at": "2026-12-27T09:30:30Z",
  "expires_epoch": 1790000000
}
```

Backend publish is not proof of ESP32 execution. Execution confirmation must arrive over `command-ack`.
