#include <Arduino.h>
#include "config.h"

// HACK: Temporary polling loop until interrupt-driven RX is ready
// NOTE: Review register map against device datasheet
// WARNING: Do not exceed 100ms poll interval on RS485 bus

void setup() {
    Serial.begin(115200);
    // TODO: Initialize Modbus RTU stack
}

void loop() {
    // REVIEW: Consider FreeRTOS task for Modbus handler
}
