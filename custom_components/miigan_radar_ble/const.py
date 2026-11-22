"""Constants for the MIIGAN Radar BLE integration."""

from __future__ import annotations

DOMAIN = "miigan_radar_ble"

CONF_MAC = "mac"
CONF_NAME = "name"

# Bluetooth UUIDs
SERVICE_UUID = "0000fee0-0000-1000-8000-00805f9b34fb"
NOTIFY_CHAR_UUID = "0000fee1-0000-1000-8000-00805f9b34fb"
WRITE_CHAR_UUID = "0000fee2-0000-1000-8000-00805f9b34fb"

# Platforms
PLATFORMS: list[str] = [
    "binary_sensor",
    "sensor",
    "switch",
    "select",
    "number",
    "button",
]

DEFAULT_POLL_INTERVAL = 60  # seconds between background getFullData health check
