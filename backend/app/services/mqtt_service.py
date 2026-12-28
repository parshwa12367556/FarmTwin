"""M12 MQTT transport boundary for FarmTwin devices."""

from __future__ import annotations

import json
import logging
import re
import ssl
import threading
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Mapping

import paho.mqtt.client as mqtt
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.database.base import ensure_utc, utcnow
from app.database.session import get_session_factory
from app.models.device import Device, DeviceHeartbeatHistory
from app.models.environment import EnvironmentReading
from app.models.iot import IotBrokerStatus, IotMessage
from app.models.location import RobotLocation
from app.models.movement import MovementCommand, ACKNOWLEDGEABLE_STATUSES
from app.models.power import PowerReading
from app.models.soil import SoilReading
from app.models.water import WaterFlowReading, WaterTankReading
from app.repositories import device_repo

from app.services.movement_transport import DispatchResult

logger = logging.getLogger("farmtwin.mqtt")

TOPIC_PREFIX = "farmtwin/v1/devices"
DEVICE_ID_PATTERN = re.compile(r"^[A-Za-z0-9_-]{1,32}$")
MESSAGE_ID_PATTERN = re.compile(r"^[A-Za-z0-9_.:-]{8,64}$")


def telemetry_topic(device_id: str) -> str:
    if not DEVICE_ID_PATTERN.fullmatch(device_id):
        raise ValueError("invalid_device_id")
    return f"{TOPIC_PREFIX}/{device_id}/telemetry"


def command_topic(device_id: str) -> str:
    if not DEVICE_ID_PATTERN.fullmatch(device_id):
        raise ValueError("invalid_device_id")
    return f"{TOPIC_PREFIX}/{device_id}/commands"


def command_ack_topic(device_id: str) -> str:
    if not DEVICE_ID_PATTERN.fullmatch(device_id):
        raise ValueError("invalid_device_id")
    return f"{TOPIC_PREFIX}/{device_id}/command-ack"


def heartbeat_topic(device_id: str) -> str:
    if not DEVICE_ID_PATTERN.fullmatch(device_id):
        raise ValueError("invalid_device_id")
    return f"{TOPIC_PREFIX}/{device_id}/heartbeat"


def status_topic(device_id: str) -> str:
    if not DEVICE_ID_PATTERN.fullmatch(device_id):
        raise ValueError("invalid_device_id")
    return f"{TOPIC_PREFIX}/{device_id}/status"


def event_topic(device_id: str) -> str:
    if not DEVICE_ID_PATTERN.fullmatch(device_id):
        raise ValueError("invalid_device_id")
    return f"{TOPIC_PREFIX}/{device_id}/events"


class MQTTService:
    name = "mqtt"

    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self._client: mqtt.Client | None = None
        self._lock = threading.Lock()
        self._connected = False
        self._last_error: str | None = None

    def is_available(self) -> bool:
        return self.settings.mqtt_enabled and self._connected

    def start(self) -> None:
        if not self.settings.mqtt_enabled:
            self._update_broker_status("not_integrated", "MQTT disabled")
            return

        self._validate_security()
        client_id = self.settings.mqtt_client_id
        try:
            client = mqtt.Client(
                callback_api_version=mqtt.CallbackAPIVersion.VERSION2,
                client_id=client_id,
                protocol=mqtt.MQTTv311,
            )
        except AttributeError:
            client = mqtt.Client(client_id=client_id, protocol=mqtt.MQTTv311)

        if self.settings.mqtt_username:
            client.username_pw_set(
                self.settings.mqtt_username,
                self.settings.mqtt_password or None,
            )

        if self.settings.mqtt_tls_enabled:
            ca_path = self.settings.mqtt_ca_cert_path
            cert_path = self.settings.mqtt_client_cert_path
            key_path = self.settings.mqtt_client_key_path
            if ca_path:
                ca_file = str(Path(ca_path).expanduser())
                client.tls_set(
                    ca_certs=ca_file,
                    certfile=str(Path(cert_path).expanduser()) if cert_path else None,
                    keyfile=str(Path(key_path).expanduser()) if key_path else None,
                    tls_version=ssl.PROTOCOL_TLS_CLIENT,
                )
            else:
                client.tls_set(tls_version=ssl.PROTOCOL_TLS_CLIENT)
        elif self.settings.environment.lower() == "production":
            raise RuntimeError("MqttTlsRequired")

        client.on_connect = self._on_connect
        client.on_disconnect = self._on_disconnect
        client.on_message = self._on_message

        self._client = client
        try:
            client.connect(
                self.settings.mqtt_broker_host,
                self.settings.mqtt_broker_port,
                keepalive=self.settings.mqtt_keepalive_seconds,
            )
            client.loop_start()
        except Exception as exc:
            self._last_error = type(exc).__name__
            logger.warning("mqtt_start_failed error=%s", self._last_error)
            self._update_broker_status("disconnected", self._last_error)

    def stop(self) -> None:
        client = self._client
        if client is not None:
            try:
                client.loop_stop()
                client.disconnect()
            except Exception as exc:
                logger.warning("mqtt_stop_failed error=%s", type(exc).__name__)
        self._connected = False
        self._update_broker_status("disconnected", "MQTT stopped")

    def dispatch(self, command: Mapping[str, object]) -> DispatchResult:
        if not self.is_available() or self._client is None:
            return DispatchResult(
                delivered=False,
                transport=self.name,
                status="failed",
                detail="mqtt_not_connected",
            )
        device_id = str(command.get("device_id", ""))
        try:
            topic = command_topic(device_id)
        except ValueError:
            return DispatchResult(
                delivered=False,
                transport=self.name,
                status="failed",
                detail="invalid_device_id",
            )

        payload = dict(command)
        issued_at = payload.get("issued_at")
        expires_at = payload.get("expires_at")
        if isinstance(issued_at, datetime):
            payload["issued_at"] = issued_at.isoformat()
        if isinstance(expires_at, datetime):
            payload["expires_at"] = expires_at.isoformat()
            payload["expires_epoch"] = int(expires_at.timestamp())
        encoded = json.dumps(payload, separators=(",", ":"), sort_keys=True).encode("utf-8")
        if len(encoded) > self.settings.mqtt_telemetry_max_bytes:
            return DispatchResult(
                delivered=False,
                transport=self.name,
                status="failed",
                detail="payload_too_large",
            )

        message_id = str(payload.get("command_id", ""))
        info = self._client.publish(topic, encoded, qos=self.settings.mqtt_qos, retain=False)
        try:
            info.wait_for_publish(timeout=self.settings.mqtt_connection_timeout_seconds)
            if getattr(info, "is_published", lambda: False)():
                self._record_message(
                    device_id=device_id,
                    direction="outbound",
                    topic=topic,
                    message_id=message_id,
                    payload_size=len(encoded),
                    status="published",
                )
                return DispatchResult(
                    delivered=True,
                    transport=self.name,
                    status="dispatched",
                    detail="published",
                )
        except RuntimeError:
            pass
        rc = getattr(info, "rc", 1)
        self._record_message(
            device_id=device_id,
            direction="outbound",
            topic=topic,
            message_id=message_id,
            payload_size=len(encoded),
            status="failed",
            error_code=f"mqtt_publish_rc_{rc}",
        )
        return DispatchResult(
            delivered=False,
            transport=self.name,
            status="failed",
            detail="publish_failed",
        )

    def _validate_security(self) -> None:
        if not self.settings.mqtt_broker_host:
            raise RuntimeError("MqttBrokerHostRequired")
        if self.settings.environment.lower() == "production":
            if not self.settings.mqtt_username or not self.settings.mqtt_password:
                raise RuntimeError("MqttCredentialsRequired")
            if not self.settings.mqtt_tls_enabled:
                raise RuntimeError("MqttTlsRequired")
        cert = self.settings.mqtt_client_cert_path
        key = self.settings.mqtt_client_key_path
        if bool(cert) != bool(key):
            raise RuntimeError("MqttClientCertificatePairRequired")
        ca = self.settings.mqtt_ca_cert_path
        if ca and not Path(ca).expanduser().is_file():
            raise RuntimeError("MqttCaCertificateNotFound")
        if cert and not Path(cert).expanduser().is_file():
            raise RuntimeError("MqttClientCertificateNotFound")
        if key and not Path(key).expanduser().is_file():
            raise RuntimeError("MqttClientKeyNotFound")

    def _on_connect(self, client: mqtt.Client, userdata: Any, flags: Any, reason_code: Any, properties: Any = None) -> None:
        success = getattr(reason_code, "value", reason_code)
        if str(success) not in ("0", "Success"):
            self._last_error = f"connect_rc_{success}"
            self._connected = False
            self._update_broker_status("disconnected", self._last_error)
            return
        self._connected = True
        self._last_error = None
        client.subscribe(f"{TOPIC_PREFIX}/+/telemetry", qos=self.settings.mqtt_qos)
        client.subscribe(f"{TOPIC_PREFIX}/+/status", qos=self.settings.mqtt_qos)
        client.subscribe(f"{TOPIC_PREFIX}/+/heartbeat", qos=self.settings.mqtt_qos)
        client.subscribe(f"{TOPIC_PREFIX}/+/command-ack", qos=self.settings.mqtt_qos)
        client.subscribe(f"{TOPIC_PREFIX}/+/events", qos=self.settings.mqtt_qos)
        self._update_broker_status("connected", None)

    def _on_disconnect(self, client: mqtt.Client, userdata: Any, disconnect_flags: Any, reason_code: Any, properties: Any = None) -> None:
        self._connected = False
        code = getattr(reason_code, "value", reason_code)
        self._last_error = f"disconnect_rc_{code}"
        self._update_broker_status("disconnected", self._last_error)

    def _on_message(self, client: mqtt.Client, userdata: Any, message: mqtt.MQTTMessage) -> None:
        try:
            topic = message.topic
            device_id, suffix = self._parse_topic(topic)
            if len(message.payload) > self.settings.mqtt_telemetry_max_bytes:
                self._record_message(device_id, "inbound", topic, "oversized", len(message.payload), "rejected", "payload_too_large")
                return
            payload = json.loads(message.payload.decode("utf-8"))
            if not isinstance(payload, dict):
                raise ValueError("payload_not_object")
            payload_device_id = payload.get("device_id")
            if payload_device_id is not None and payload_device_id != device_id:
                raise ValueError("device_topic_mismatch")
            if not MESSAGE_ID_PATTERN.fullmatch(str(payload.get("msg_id", ""))):
                raise ValueError("invalid_message_id")
            if payload.get("schema_version") not in (1, "1"):
                raise ValueError("unsupported_schema_version")
            ts = payload.get("ts")
            if ts:
                parsed = datetime.fromisoformat(str(ts).replace("Z", "+00:00"))
                if parsed.tzinfo is None:
                    raise ValueError("timestamp_timezone_required")
                if abs((utcnow() - parsed.astimezone(timezone.utc)).total_seconds()) > 300:
                    raise ValueError("timestamp_skew")

            factory = get_session_factory()
            with factory() as db:
                device = device_repo.get_device_by_public_id(db, device_id)
                if device is None or device.status != "active":
                    raise ValueError("invalid_device")

                message_id = str(payload["msg_id"])
                existing = db.scalars(
                    select(IotMessage).where(
                        IotMessage.device_id == device.id,
                        IotMessage.direction == "inbound",
                        IotMessage.message_id == message_id,
                    )
                ).first()
                if existing is not None:
                    self._record_message(device_id, "inbound", topic, message_id, len(message.payload), "rejected", "replay_detected")
                    return

                if suffix == "heartbeat":
                    device.last_seen_at = utcnow()
                    device.last_ip = None
                    db.add(DeviceHeartbeatHistory(
                        device_id=device.id,
                        message_id=str(payload["msg_id"]),
                        received_at=utcnow(),
                        firmware_version=(
                            str(payload.get("firmware_version", ""))[:50]
                            if payload.get("firmware_version") is not None
                            else None
                        ),
                    ))
                elif suffix == "command-ack":
                    self._process_ack(db, device, payload)
                elif suffix == "telemetry":
                    self._process_telemetry(db, device, payload)
                elif suffix == "status":
                    device.last_seen_at = utcnow()
                elif suffix == "events":
                    event_type = str(payload.get("event_type", ""))
                    if event_type not in ("obstacle_stop", "obstacle_clear"):
                        raise ValueError("invalid_event_type")
                    device.last_seen_at = utcnow()

                db.commit()
                self._record_message(device_id, "inbound", topic, message_id, len(message.payload), "received")
        except Exception as exc:
            logger.warning("mqtt_message_rejected topic=%s error=%s", getattr(message, "topic", ""), type(exc).__name__)
            try:
                topic = getattr(message, "topic", "")
                parts = str(topic).split("/")
                device_id = parts[3] if len(parts) > 3 else "unknown"
                self._record_message(
                    device_id if DEVICE_ID_PATTERN.fullmatch(device_id) else None,
                    "inbound",
                    topic,
                    "invalid",
                    len(getattr(message, "payload", b"")),
                    "rejected",
                    type(exc).__name__,
                )
            except Exception as record_exc:
                logger.warning(
                    "mqtt_rejection_record_failed topic=%s error=%s",
                    getattr(message, "topic", ""),
                    type(record_exc).__name__,
                )

    def _parse_topic(self, topic: str) -> tuple[str, str]:
        parts = topic.split("/")
        if len(parts) != 5 or parts[:3] != ["farmtwin", "v1", "devices"]:
            raise ValueError("invalid_topic")
        device_id = parts[3]
        suffix = parts[4]
        if not DEVICE_ID_PATTERN.fullmatch(device_id):
            raise ValueError("invalid_device_id")
        if suffix not in ("telemetry", "status", "heartbeat", "command-ack", "events"):
            raise ValueError("invalid_topic_suffix")
        return device_id, suffix

    def _process_ack(self, db: Session, device: Device, payload: Mapping[str, Any]) -> None:
        command_id = str(payload.get("command_id", ""))
        if not re.fullmatch(r"^cmd-[A-Za-z0-9_.:-]{8,48}$", command_id):
            raise ValueError("invalid_command_id")
        command = db.scalars(
            select(MovementCommand).where(
                MovementCommand.command_id == command_id,
                MovementCommand.device_id == device.id,
            )
        ).first()
        if command is None or command.status not in ACKNOWLEDGEABLE_STATUSES:
            raise ValueError("invalid_command_ack")
        status = payload.get("status")
        if status in ("accepted", "executed"):
            command.status = "acknowledged" if status == "accepted" else "completed"
            command.acknowledged_at = utcnow()
            if status == "executed":
                command.finished_at = utcnow()
        elif status in ("rejected", "failed"):
            command.status = "rejected" if status == "rejected" else "failed"
            command.reason = str(payload.get("reason", "device_rejected"))[:100]
            command.finished_at = utcnow()
        else:
            raise ValueError("invalid_ack_status")

    def _process_telemetry(self, db: Session, device: Device, payload: Mapping[str, Any]) -> None:
        now = utcnow()
        ts = payload.get("ts")
        recorded = datetime.fromisoformat(str(ts).replace("Z", "+00:00")) if ts else now
        recorded = recorded.replace(tzinfo=timezone.utc) if recorded.tzinfo is None else recorded.astimezone(timezone.utc)
        message_id = str(payload["msg_id"])
        data = payload.get("readings")
        if not isinstance(data, dict):
            raise ValueError("missing_readings")

        if "soil_moisture" in data or "soil_ph" in data:
            moisture = data.get("soil_moisture")
            ph = data.get("soil_ph")
            if moisture is not None and not 0 <= float(moisture) <= 100:
                raise ValueError("invalid_soil_moisture")
            if ph is not None and not 0 <= float(ph) <= 14:
                raise ValueError("invalid_soil_ph")
            db.add(SoilReading(
                device_id=device.id,
                message_id=message_id,
                schema_version="1",
                soil_moisture_raw=moisture,
                soil_ph_raw=ph,
                source="measured",
                recorded_at=recorded,
                received_at=now,
            ))

        if "temperature_c" in data or "humidity_percent" in data or "rain_status" in data:
            temperature = data.get("temperature_c")
            humidity = data.get("humidity_percent")
            rain = data.get("rain_status")
            if temperature is not None and not -40 <= float(temperature) <= 80:
                raise ValueError("invalid_temperature")
            if humidity is not None and not 0 <= float(humidity) <= 100:
                raise ValueError("invalid_humidity")
            if rain is not None and rain not in ("dry", "rain"):
                raise ValueError("invalid_rain_status")
            db.add(EnvironmentReading(
                device_id=device.id,
                message_id=message_id,
                schema_version="1",
                temperature_c=temperature,
                humidity_percent=humidity,
                rain_status=rain,
                source="measured",
                recorded_at=recorded,
                received_at=now,
            ))

        if "latitude" in data and "longitude" in data:
            latitude = float(data["latitude"])
            longitude = float(data["longitude"])
            if not -90 <= latitude <= 90 or not -180 <= longitude <= 180:
                raise ValueError("invalid_gps")
            association = getattr(device, "active_association", None)
            if association is None:
                raise ValueError("device_not_associated")
            db.add(RobotLocation(
                robot_id=association.robot_id,
                device_id=device.id,
                message_id=message_id,
                schema_version="1",
                latitude=latitude,
                longitude=longitude,
                accuracy_meters=data.get("accuracy_meters"),
                altitude_meters=data.get("altitude_meters"),
                speed_mps=data.get("speed_mps"),
                heading_degrees=data.get("heading_degrees"),
                fix_quality=data.get("fix_quality"),
                device_timestamp=recorded,
                received_at=now,
            ))

        if "tank_level_percent" in data:
            tank_level = float(data["tank_level_percent"])
            if not 0 <= tank_level <= 100:
                raise ValueError("invalid_tank_level")
            db.add(WaterTankReading(
                device_id=device.id,
                message_id=message_id,
                schema_version="1",
                tank_level_percent=tank_level,
                water_liters=data.get("water_liters"),
                tank_capacity_liters=data.get("tank_capacity_liters"),
                source="measured",
                recorded_at=recorded,
                received_at=now,
            ))

        if "flow_rate_lpm" in data:
            flow = float(data["flow_rate_lpm"])
            if flow < 0:
                raise ValueError("invalid_flow_rate")
            db.add(WaterFlowReading(
                device_id=device.id,
                message_id=message_id,
                schema_version="1",
                flow_rate_lpm=flow,
                total_liters=data.get("total_liters"),
                source="measured",
                recorded_at=recorded,
                received_at=now,
            ))

        if "battery_percent" in data or "battery_voltage" in data or "solar_voltage" in data:
            battery = data.get("battery_percent")
            battery_voltage = data.get("battery_voltage")
            solar_voltage = data.get("solar_voltage")
            if battery is not None and not 0 <= float(battery) <= 100:
                raise ValueError("invalid_battery_percent")
            association = getattr(device, "active_association", None)
            db.add(PowerReading(
                device_id=device.id,
                robot_id=association.robot_id if association is not None else None,
                message_id=message_id,
                schema_version="1",
                battery_percent=battery,
                battery_voltage=battery_voltage,
                battery_current_a=data.get("battery_current_a"),
                solar_voltage=solar_voltage,
                solar_current_a=data.get("solar_current_a"),
                solar_charging=data.get("solar_charging"),
                source="measured",
                recorded_at=recorded,
                received_at=now,
            ))

    def _record_message(
        self,
        device_id: str | None,
        direction: str,
        topic: str,
        message_id: str,
        payload_size: int,
        status: str,
        error_code: str | None = None,
    ) -> None:
        factory = get_session_factory()
        try:
            with factory() as db:
                device = device_repo.get_device_by_public_id(db, device_id) if device_id else None
                db.add(IotMessage(
                    device_id=device.id if device else None,
                    direction=direction,
                    protocol="mqtt",
                    topic=str(topic)[:200],
                    message_id=str(message_id)[:64],
                    payload_size_bytes=max(payload_size, 0),
                    status=status,
                    error_code=error_code[:64] if error_code else None,
                    received_at=utcnow(),
                ))
                db.commit()
        except Exception as exc:
            logger.warning("mqtt_message_persistence_failed error=%s", type(exc).__name__)

    def _update_broker_status(self, status: str, last_error: str | None) -> None:
        factory = get_session_factory()
        try:
            with factory() as db:
                row = db.scalars(
                    select(IotBrokerStatus).where(IotBrokerStatus.broker_name == "default_mqtt")
                ).first()
                if row is None:
                    row = IotBrokerStatus(
                        broker_name="default_mqtt",
                        host=self.settings.mqtt_broker_host,
                        port=self.settings.mqtt_broker_port,
                        tls_enabled=self.settings.mqtt_tls_enabled,
                        status=status,
                    )
                    db.add(row)
                else:
                    row.host = self.settings.mqtt_broker_host
                    row.port = self.settings.mqtt_broker_port
                    row.tls_enabled = self.settings.mqtt_tls_enabled
                    row.status = status
                    row.last_error = last_error
                    row.checked_at = utcnow()
                    if status == "connected":
                        row.last_connected_at = utcnow()
                        row.last_error = None
                db.commit()
        except Exception as exc:
            logger.warning("mqtt_broker_status_persistence_failed error=%s", type(exc).__name__)
