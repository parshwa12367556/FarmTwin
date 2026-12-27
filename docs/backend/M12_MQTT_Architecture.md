# M12 MQTT Architecture

```text
ESP32
  -> Wi-Fi
  -> MQTT broker
  -> FastAPI MQTT client
  -> topic/device validation
  -> existing module models/services
  -> SQLite/SQLAlchemy
  -> SSE and Dashboard/Digital Twin
```

M12 is separated into:

- `app/services/mqtt_service.py`: broker lifecycle, publish, subscribe and message routing.
- `app/services/movement_transport.py`: M06 transport interface.
- `app/modules/extended/router.py`: broker/message status API.
- `esp32/`: firmware project.

MQTT is disabled by default. When enabled, M12 starts once with FastAPI and remains independent from HTTP request handlers. Broker state is stored in `iot_broker_status`; inbound/outbound processing records `iot_messages`.
