# ESP32 Modbus Controller

A firmware project for reading industrial sensors over Modbus RS485 using ESP32.

## Hardware

- ESP32-DevKitC v4
- MAX485 RS485 transceiver
- Various Modbus RTU sensors

## Features

- Modbus RTU master implementation
- Multiple slave device support
- JSON output over UART/WiFi
- OTA firmware updates

## Setup

```bash
# Requires PlatformIO
pio run
pio upload
```

## TODO

See TODO.md for outstanding tasks.
