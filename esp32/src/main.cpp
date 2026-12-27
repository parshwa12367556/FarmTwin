#include <Arduino.h>
#include <WiFi.h>
#include <WiFiClientSecure.h>
#include <PubSubClient.h>
#include <ArduinoJson.h>
#include <esp_task_wdt.h>

#include "../include/secrets.h"

#ifndef DEVICE_ID
#error "Define DEVICE_ID in include/secrets.h"
#endif

// Pin assignments are intentionally not assumed. Set actual verified wiring here.
// Use -1 to disable an interface until hardware verification is complete.
#ifndef ESTOP_PIN
#define ESTOP_PIN -1
#endif
#ifndef MOTOR_LEFT_FORWARD_PIN
#define MOTOR_LEFT_FORWARD_PIN -1
#endif
#ifndef MOTOR_LEFT_REVERSE_PIN
#define MOTOR_LEFT_REVERSE_PIN -1
#endif
#ifndef MOTOR_RIGHT_FORWARD_PIN
#define MOTOR_RIGHT_FORWARD_PIN -1
#endif
#ifndef MOTOR_RIGHT_REVERSE_PIN
#define MOTOR_RIGHT_REVERSE_PIN -1
#endif
#ifndef PUMP_PIN
#define PUMP_PIN -1
#endif

constexpr uint32_t HEARTBEAT_INTERVAL_MS = 30000;
constexpr uint32_t COMMAND_TIMEOUT_MS = 1000;
constexpr uint32_t MQTT_RECONNECT_DELAY_MS = 5000;
constexpr char MQTT_SCHEMA_VERSION[] = "1";

WiFiClientSecure tlsClient;
PubSubClient mqtt(tlsClient);

uint32_t lastHeartbeatMs = 0;
uint32_t lastCommandMs = 0;
bool estopActive = false;
String lastCommandId;

String topic(const char *suffix) {
  return String("farmtwin/v1/devices/") + DEVICE_ID + "/" + suffix;
}

void allActuatorsSafe() {
  if (MOTOR_LEFT_FORWARD_PIN >= 0) digitalWrite(MOTOR_LEFT_FORWARD_PIN, LOW);
  if (MOTOR_LEFT_REVERSE_PIN >= 0) digitalWrite(MOTOR_LEFT_REVERSE_PIN, LOW);
  if (MOTOR_RIGHT_FORWARD_PIN >= 0) digitalWrite(MOTOR_RIGHT_FORWARD_PIN, LOW);
  if (MOTOR_RIGHT_REVERSE_PIN >= 0) digitalWrite(MOTOR_RIGHT_REVERSE_PIN, LOW);
  if (PUMP_PIN >= 0) digitalWrite(PUMP_PIN, LOW);
}

void publishJson(const char *suffix, JsonDocument &doc) {
  char buffer[1024];
  const size_t size = serializeJson(doc, buffer, sizeof(buffer));
  mqtt.publish(topic(suffix).c_str(), reinterpret_cast<const uint8_t *>(buffer), size, false);
}

void publishStatus(const char *status) {
  StaticJsonDocument<256> doc;
  doc["schema_version"] = MQTT_SCHEMA_VERSION;
  doc["device_id"] = DEVICE_ID;
  doc["msg_id"] = String("status-") + millis();
  doc["status"] = status;
  publishJson("status", doc);
}

void publishAck(const char *commandId, const char *ackStatus, const char *reason = nullptr) {
  StaticJsonDocument<384> doc;
  doc["schema_version"] = MQTT_SCHEMA_VERSION;
  doc["device_id"] = DEVICE_ID;
  doc["msg_id"] = String("ack-") + millis();
  doc["command_id"] = commandId;
  doc["status"] = ackStatus;
  if (reason != nullptr) doc["reason"] = reason;
  publishJson("command-ack", doc);
}

bool commandExpired(JsonDocument &doc) {
  if (!doc["expires_at"].is<const char *>()) return true;
  const String expires = doc["expires_at"].as<String>();
  if (expires.isEmpty()) return true;
  // Backend timestamps are authoritative. This firmware currently rejects
  // commands unless a numeric expires_epoch field is supplied.
  if (!doc["expires_epoch"].is<unsigned long>()) return true;
  return static_cast<uint64_t>(doc["expires_epoch"].as<unsigned long>()) * 1000ULL <= millis();
}

void stopForSafety(const char *reason) {
  estopActive = true;
  allActuatorsSafe();
  publishStatus(reason);
}

void handleCommand(byte *payload, unsigned int length) {
  StaticJsonDocument<1024> doc;
  if (deserializeJson(doc, payload, length) != DeserializationError::Ok) {
    publishAck("unknown", "rejected", "invalid_json");
    allActuatorsSafe();
    return;
  }

  const char *schema = doc["schema_version"];
  const char *commandId = doc["command_id"];
  const char *action = doc["action"];
  if (!schema || strcmp(schema, MQTT_SCHEMA_VERSION) != 0 ||
      !commandId || strlen(commandId) < 8 || !action) {
    publishAck(commandId ? commandId : "unknown", "rejected", "invalid_command");
    allActuatorsSafe();
    return;
  }

  if (lastCommandId == commandId) {
    publishAck(commandId, "rejected", "duplicate_command");
    allActuatorsSafe();
    return;
  }
  lastCommandId = commandId;

  if (commandExpired(doc)) {
    publishAck(commandId, "rejected", "expired_command");
    allActuatorsSafe();
    return;
  }

  if (ESTOP_PIN >= 0 && digitalRead(ESTOP_PIN) == LOW) {
    stopForSafety("emergency_stop");
    publishAck(commandId, "rejected", "emergency_stop");
    return;
  }

  if (strcmp(action, "stop") == 0 || strcmp(action, "emergency_stop") == 0) {
    allActuatorsSafe();
    publishAck(commandId, "executed");
    estopActive = strcmp(action, "emergency_stop") == 0;
    return;
  }

  if (estopActive) {
    publishAck(commandId, "rejected", "safety_reset_required");
    allActuatorsSafe();
    return;
  }

  // Movement and pump implementation remains pin/driver-specific.
  publishAck(commandId, "rejected", "hardware_interface_pending");
  allActuatorsSafe();
}

void mqttCallback(char *topic, byte *payload, unsigned int length) {
  lastCommandMs = millis();
  if (String(topic) == topic("commands")) {
    handleCommand(payload, length);
  }
}

void reconnectMqtt() {
  while (!mqtt.connected()) {
    if (WiFi.status() != WL_CONNECTED) return;
    if (mqtt.connect(DEVICE_ID, MQTT_USERNAME, MQTT_PASSWORD)) {
      mqtt.subscribe(topic("commands").c_str(), 1);
      publishStatus("connected");
    } else {
      delay(MQTT_RECONNECT_DELAY_MS);
    }
  }
}

void setup() {
  Serial.begin(115200);
  allActuatorsSafe();
  pinMode(LED_BUILTIN, OUTPUT);
  digitalWrite(LED_BUILTIN, LOW);
  if (ESTOP_PIN >= 0) pinMode(ESTOP_PIN, INPUT_PULLUP);

  if (MOTOR_LEFT_FORWARD_PIN >= 0) pinMode(MOTOR_LEFT_FORWARD_PIN, OUTPUT);
  if (MOTOR_LEFT_REVERSE_PIN >= 0) pinMode(MOTOR_LEFT_REVERSE_PIN, OUTPUT);
  if (MOTOR_RIGHT_FORWARD_PIN >= 0) pinMode(MOTOR_RIGHT_FORWARD_PIN, OUTPUT);
  if (MOTOR_RIGHT_REVERSE_PIN >= 0) pinMode(MOTOR_RIGHT_REVERSE_PIN, OUTPUT);
  if (PUMP_PIN >= 0) pinMode(PUMP_PIN, OUTPUT);

  tlsClient.setCACert(MQTT_CA_CERT);
  WiFi.mode(WIFI_STA);
  WiFi.begin(WIFI_SSID, WIFI_PASSWORD);
  mqtt.setServer(MQTT_HOST, MQTT_PORT);
  mqtt.setCallback(mqttCallback);
  mqtt.setBufferSize(1024);

  esp_task_wdt_init(30, true);
  esp_task_wdt_add(NULL);
}

void loop() {
  esp_task_wdt_reset();
  if (WiFi.status() != WL_CONNECTED) {
    allActuatorsSafe();
    return;
  }
  if (!mqtt.connected()) reconnectMqtt();
  mqtt.loop();

  if (lastCommandMs != 0 && millis() - lastCommandMs > COMMAND_TIMEOUT_MS) {
    // Communication timeout deliberately stops actuators. Command timeout
    // itself is not an emergency reset: it requires safe reinitialization.
    allActuatorsSafe();
  }

  if (ESTOP_PIN >= 0 && digitalRead(ESTOP_PIN) == LOW) {
    stopForSafety("emergency_stop");
  }

  if (millis() - lastHeartbeatMs >= HEARTBEAT_INTERVAL_MS) {
    StaticJsonDocument<256> doc;
    doc["schema_version"] = MQTT_SCHEMA_VERSION;
    doc["device_id"] = DEVICE_ID;
    doc["msg_id"] = String("hb-") + millis();
    doc["firmware_version"] = "0.1.0";
    publishJson("heartbeat", doc);
    lastHeartbeatMs = millis();
  }
}
