// ESP32 Modbus Controller — main firmware

#include <Arduino.h>
#include <ModbusMaster.h>
#include <ArduinoJson.h>
#include "config.h"

ModbusMaster node;

// TODO: Add retry logic with exponential backoff for failed Modbus reads
// FIXME: Baud rate hardcoded — should read from EEPROM config
// BUG: CRC errors not properly handled when RS485 line is noisy

void preTransmission() {
  digitalWrite(RS485_DIR_PIN, HIGH);
}

void postTransmission() {
  digitalWrite(RS485_DIR_PIN, LOW);
}

void setup() {
  Serial.begin(115200);
  Serial2.begin(MODBUS_BAUD, SERIAL_8N1, RS485_RX_PIN, RS485_TX_PIN);
  pinMode(RS485_DIR_PIN, OUTPUT);
  digitalWrite(RS485_DIR_PIN, LOW);

  node.begin(SLAVE_ID, Serial2);
  node.preTransmission(preTransmission);
  node.postTransmission(postTransmission);

  // NOTE: Allow RS485 line to settle before first read
  delay(500);
}

void loop() {
  uint8_t result;
  StaticJsonDocument<256> doc;

  // Read 4 holding registers from address 0x0000
  result = node.readHoldingRegisters(0x0000, 4);

  if (result == node.ku8MBSuccess) {
    doc["status"] = "ok";
    doc["temp"]     = node.getResponseBuffer(0) * 0.1f;
    doc["humidity"] = node.getResponseBuffer(1) * 0.1f;
    doc["pressure"] = node.getResponseBuffer(2);
    doc["co2"]      = node.getResponseBuffer(3);
  } else {
    doc["status"] = "error";
    doc["code"]   = result;
    // HACK: Reset node on repeated failures — should track error count properly
    node.begin(SLAVE_ID, Serial2);
  }

  serializeJson(doc, Serial);
  Serial.println();

  delay(READ_INTERVAL_MS);
}
