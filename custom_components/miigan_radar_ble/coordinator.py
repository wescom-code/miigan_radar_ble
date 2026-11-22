"""DataUpdateCoordinator for MIIGAN Radar BLE integration."""

from __future__ import annotations

import asyncio
from datetime import timedelta
import logging
from typing import Any

from bleak import BleakClient
from bleak.exc import BleakError

from homeassistant.components import bluetooth
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .const import (
    DEFAULT_POLL_INTERVAL,
    DOMAIN,
    NOTIFY_CHAR_UUID,
    WRITE_CHAR_UUID,
)
from .devices import get_device_handler
from .protocol import build_query_full_data, parse_response_packet

_LOGGER = logging.getLogger(__name__)


class MiiganDataUpdateCoordinator(DataUpdateCoordinator[dict[str, Any]]):
    """Coordinator to manage BLE connection, state tracking, and commands."""

    def __init__(self, hass: HomeAssistant, mac: str, name: str) -> None:
        """Initialize the coordinator."""
        super().__init__(
            hass,
            _LOGGER,
            name=f"{DOMAIN}_{mac}",
            update_interval=timedelta(seconds=DEFAULT_POLL_INTERVAL),
        )
        self.mac = mac.upper()
        self.device_name = name
        self.device = get_device_handler(self.mac, self.device_name)
        
        # State store
        self.data: dict[str, Any] = {
            "presence": False,
            "motion": False,
            "presence_detail": "unoccupied",
            "distance": 0,
            "ambient_light": "dark",
            "breaker_switch": True,
            "radar_switch": True,
            "storage_switch": True,
            "gates": [1, 1, 1, 1, 0, 0, 0, 0, 0, 0],
            "work_mode": "radar_induction",
            "duration_mode": "normally_off",
            "light_delay": 10,
            "standby_time": 10,
            "photosensitive_mode": "dim",
            "sensitivity": 6,
            "standby_brightness": 30,
            "device_name": name,
            "firmware_version": "1.0.0",
        }

        self._client: BleakClient | None = None
        self._lock = asyncio.Lock()
        self._is_connecting = False
        self._disconnect_callbacks: list[callback] = []

    @property
    def is_connected(self) -> bool:
        """Return True if BLE client is actively connected."""
        return self._client is not None and self._client.is_connected

    async def _async_update_data(self) -> dict[str, Any]:
        """Periodic background refresh to sync full data."""
        if not self.is_connected:
            try:
                await self.async_ensure_connected()
            except Exception as err:
                _LOGGER.debug("Could not connect to %s during periodic poll: %s", self.mac, err)
                return self.data

        try:
            await self.async_send_command(build_query_full_data())
        except Exception as err:
            _LOGGER.debug("Error requesting full data from %s: %s", self.mac, err)

        return self.data

    async def async_ensure_connected(self) -> None:
        """Ensure connection to the device and active notification subscription."""
        async with self._lock:
            if self.is_connected:
                return

            ble_device = bluetooth.async_ble_device_from_address(
                self.hass, self.mac, connectable=True
            )
            if not ble_device:
                raise UpdateFailed(f"Could not find BLE device {self.mac}")

            _LOGGER.debug("Connecting to MIIGAN BLE device: %s", self.mac)
            client = BleakClient(ble_device, disconnected_callback=self._on_disconnected)
            await client.connect(timeout=15.0)

            # Subscribe to notifications
            await client.start_notify(NOTIFY_CHAR_UUID, self._on_notification)
            self._client = client
            _LOGGER.info("Connected and subscribed to %s", self.mac)

            # Initial query for full state
            cmd = build_query_full_data()
            await client.write_gatt_char(WRITE_CHAR_UUID, cmd, response=True)

    def _on_disconnected(self, client: BleakClient) -> None:
        """Handle disconnection event."""
        _LOGGER.warning("Disconnected from MIIGAN BLE device: %s", self.mac)
        self._client = None
        for cb in self._disconnect_callbacks:
            cb()

    def _on_notification(self, sender: Any, data: bytearray) -> None:
        """Handle incoming notification packet from device."""
        parsed = parse_response_packet(data)
        if not parsed:
            return

        cmd_id, val = parsed
        _LOGGER.debug("Received packet from %s: Cmd=0x%02X Val=%s", self.mac, cmd_id, val)

        changed = self.device.process_incoming_packet(cmd_id, val, self.data)
        if changed:
            self.async_set_updated_data(self.data)

    async def async_send_command(self, packet: bytes) -> bool:
        """Send command packet to device and handle connection if needed."""
        async with self._lock:
            if not self.is_connected:
                ble_device = bluetooth.async_ble_device_from_address(
                    self.hass, self.mac, connectable=True
                )
                if not ble_device:
                    _LOGGER.error("BLE device %s not available to send command", self.mac)
                    return False

                client = BleakClient(ble_device, disconnected_callback=self._on_disconnected)
                await client.connect(timeout=15.0)
                await client.start_notify(NOTIFY_CHAR_UUID, self._on_notification)
                self._client = client

            try:
                await self._client.write_gatt_char(WRITE_CHAR_UUID, packet, response=True)
                _LOGGER.debug("Successfully sent command %s to %s", packet.hex().upper(), self.mac)
                return True
            except BleakError as err:
                _LOGGER.error("Failed to write to %s: %s", self.mac, err)
                return False

    async def async_disconnect(self) -> None:
        """Disconnect BLE client."""
        async with self._lock:
            if self._client and self._client.is_connected:
                try:
                    await self._client.stop_notify(NOTIFY_CHAR_UUID)
                except Exception:
                    pass
                await self._client.disconnect()
            self._client = None
