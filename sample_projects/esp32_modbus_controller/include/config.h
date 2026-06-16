#ifndef CONFIG_H
#define CONFIG_H

#define MODBUS_SLAVE_ID 1
#define RS485_TX_PIN 17
#define RS485_RX_PIN 16

// TODO: Add configurable baud rate via web interface
// FIXME: HIGH - Modbus timeout too short on slow devices
// BUG: Register 0x10 returns stale data after reset

#endif
