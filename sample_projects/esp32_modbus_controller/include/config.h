#pragma once

// RS485 pin assignments
#define RS485_TX_PIN     17
#define RS485_RX_PIN     16
#define RS485_DIR_PIN    4

// Modbus configuration
#define SLAVE_ID         1
#define MODBUS_BAUD      9600

// Polling interval
#define READ_INTERVAL_MS 2000

// TODO: Add WiFi SSID/password config (move to separate secrets file)
// REVIEW: Should we use NVS instead of #defines for runtime config?
