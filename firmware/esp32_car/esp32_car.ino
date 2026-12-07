#include <Arduino.h>
#include <PubSubClient.h>
#include <WiFi.h>

#include <cstdio>
#include <string>

#include "config.h"
#include "motor_driver.h"
#include "../../core/include/vehicle/core.hpp"

#if __has_include("secrets.h")
#include "secrets.h"
#else
#include "secrets.example.h"
#endif

WiFiClient wifiClient;
PubSubClient mqttClient(wifiClient);
MotorDriver motorDriver(kMotorPins, kMotorCount);
vehicle::CommandWatchdog commandWatchdog;

String commandTopic;
String statusTopic;
std::uint32_t lastReconnectAttemptMs = 0;
std::uint32_t lastStatusMs = 0;

void publishStatus() {
    const vehicle::DriveCommand command =
        commandWatchdog.effectiveCommand(millis());
    char payload[160] = {};
    std::snprintf(payload, sizeof(payload),
                  "{\"online\":%s,\"command\":\"%s\","
                  "\"speed\":%u,\"seq\":%lu,\"uptime_ms\":%lu}",
                  mqttClient.connected() ? "true" : "false",
                  vehicle::commandName(command.command),
                  static_cast<unsigned>(command.speed),
                  static_cast<unsigned long>(command.sequence),
                  static_cast<unsigned long>(millis()));
    if (mqttClient.connected()) {
        mqttClient.publish(statusTopic.c_str(), payload, true);
    }
}

void applyEffectiveCommand() {
    const vehicle::DriveCommand command =
        commandWatchdog.effectiveCommand(millis());
    motorDriver.apply(vehicle::mixMotors(command.command, command.speed));
}

void mqttCallback(char* topic, byte* payload, unsigned int length) {
    if (commandTopic != topic) {
        return;
    }

    const std::string message(reinterpret_cast<char*>(payload), length);
    const auto command = vehicle::parseCommand(message);
    if (!command.has_value()) {
        motorDriver.stop();
        publishStatus();
        return;
    }

    commandWatchdog.accept(*command, millis());
    applyEffectiveCommand();
    publishStatus();
}

void connectWifiIfNeeded() {
    if (WiFi.status() == WL_CONNECTED) {
        return;
    }
    WiFi.mode(WIFI_STA);
    WiFi.begin(WIFI_SSID, WIFI_PASSWORD);
}

bool connectMqtt() {
    const String clientId = String("esp32-") + kCarId;
    const char* offlinePayload =
        "{\"online\":false,\"command\":\"STOP\",\"speed\":0}";
    bool connected = false;
    if (MQTT_USERNAME[0] == '\0') {
        connected = mqttClient.connect(clientId.c_str(), statusTopic.c_str(),
                                       0, true, offlinePayload);
    } else {
        connected = mqttClient.connect(
            clientId.c_str(), MQTT_USERNAME, MQTT_PASSWORD,
            statusTopic.c_str(), 0, true, offlinePayload);
    }
    if (connected) {
        mqttClient.subscribe(commandTopic.c_str());
        publishStatus();
    }
    return connected;
}

void setup() {
    Serial.begin(115200);
    commandTopic = String("car/") + kCarId + "/command";
    statusTopic = String("car/") + kCarId + "/status";

    motorDriver.begin();
    motorDriver.stop();
    connectWifiIfNeeded();
    mqttClient.setServer(MQTT_HOST, MQTT_PORT);
    mqttClient.setCallback(mqttCallback);
}

void loop() {
    const std::uint32_t now = millis();
    applyEffectiveCommand();
    connectWifiIfNeeded();

    if (WiFi.status() == WL_CONNECTED && !mqttClient.connected() &&
        static_cast<std::uint32_t>(now - lastReconnectAttemptMs) >=
            kReconnectIntervalMs) {
        lastReconnectAttemptMs = now;
        motorDriver.stop();
        connectMqtt();
    }

    if (mqttClient.connected()) {
        mqttClient.loop();
    }

    applyEffectiveCommand();
    if (static_cast<std::uint32_t>(now - lastStatusMs) >= kStatusIntervalMs) {
        lastStatusMs = now;
        publishStatus();
    }
}
