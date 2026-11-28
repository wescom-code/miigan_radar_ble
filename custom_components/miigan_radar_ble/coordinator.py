"""DataUpdateCoordinator for MIIGAN Radar BLE integration."""

from __future__ import annotations

import asyncio
from datetime import timedelta
import logging
from typing import Any

from bleak import BleakClient
from bleak.exc import BleakError

from homeassistant.components import bluetooth
from homeassistant.components.bluetooth import (
    BluetoothChange,
    BluetoothScanningMode,
    BluetoothServiceInfoBleak,
)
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

try:
    from bleak_retry_connector import (
        BleakClientWithServiceCache,
        close_stale_connections_by_address,
        establish_connection,
    )
except ImportError:
    BleakClientWithServiceCache = BleakClient  # type: ignore[misc,assignment]

    async def close_stale_connections_by_address(address: str) -> None:
        """Fallback when bleak-retry-connector is not available."""

    async def establish_connection(
        client_class: type[BleakClient],
        device: Any,
        name: str,
        disconnected_callback: Any = None,
        max_attempts: int = 3,
        use_services_cache: bool = True,
        ble_device_callback: Any = None,
    ) -> BleakClient:
        """Fallback connection without retry connector."""
        client = client_class(device, disconnected_callback=disconnected_callback)
        await client.connect(timeout=15.0)
        return client

_LOGGER = logging.getLogger(__name__)


class MiiganDataUpdateCoordinator(DataUpdateCoordinator[dict[str, Any]]):
    """Coordinator to manage BLE connection, state tracking, and commands."""

    def __init__(
        self,
        hass: HomeAssistant,
        mac: str,
        name: str,
        entry: Any = None,
    ) -> None:
        """Initialize the coordinator."""
        super().__init__(
            hass,
            _LOGGER,
            name=f"{DOMAIN}_{mac}",
            update_interval=timedelta(seconds=DEFAULT_POLL_INTERVAL),
        )
        self.mac = mac.upper()
        self.device_name = name
        self.config_entry = entry
        self.device = get_device_handler(self.mac, self.device_name)
        self._synced_registry_meta: tuple[Any, ...] | None = None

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
            "firmware_version": None,
        }

        self._client: BleakClient | None = None
        self._lock = asyncio.Lock()
        self._connect_lock = asyncio.Lock()
        self._is_connecting = False
        self._connected = False
        self._ble_device: Any | None = None
        self._rssi: int | None = None
        self._consecutive_connect_failures: int = 0
        self._disconnect_callbacks: list[callback] = []
        self._retry_timer_handle: asyncio.TimerHandle | None = None
        self._unloaded: bool = False

    def _schedule_reconnect(self, delay: float = 5.0) -> None:
        """Schedule a background reconnect attempt if not already running."""
        if self._unloaded or not self.hass.is_running or self.is_connected or self._is_connecting:
            return
        if self._retry_timer_handle is not None:
            self._retry_timer_handle.cancel()
            self._retry_timer_handle = None

        self._retry_timer_handle = self.hass.loop.call_later(
            delay,
            lambda: self.hass.async_create_task(self.async_ensure_connected()),
        )

    @property
    def is_connected(self) -> bool:
        """Return True if BLE client is actively connected."""
        return self._connected and self._client is not None and self._client.is_connected

    @property
    def rssi(self) -> int | None:
        """Return the most recently received BLE advertisement RSSI."""
        return self._rssi

    async def async_setup(self) -> None:
        """Initiate background initial connection."""
        self.hass.async_create_task(self.async_ensure_connected())

    @callback
    def handle_bluetooth_advertisement(
        self,
        service_info: BluetoothServiceInfoBleak,
        change: Any = None,
    ) -> None:
        """Handle incoming bluetooth advertisement."""
        if self._unloaded:
            return
        if service_info.device:
            self._ble_device = service_info.device
        if service_info.rssi is not None and self._rssi != service_info.rssi:
            self._rssi = service_info.rssi
            self.async_update_listeners()

        # Proactively trigger reconnect when fresh advertisement is heard after a disconnect
        if not self.is_connected and not self._is_connecting and service_info.device:
            self._consecutive_connect_failures = 0
            if self._retry_timer_handle is not None:
                self._retry_timer_handle.cancel()
                self._retry_timer_handle = None
            _LOGGER.debug(
                "Fresh advertisement from %s (RSSI: %s), triggering background reconnect",
                self.mac,
                service_info.rssi,
            )
            self.hass.async_create_task(self.async_ensure_connected())

    def _get_ble_device(self) -> Any:
        """Fetch fresh BLE device from HA bluetooth manager with multi-tier fallback."""
        clean_mac = self.mac.upper()

        # 1. Preferred: HA bluetooth manager connectable device
        dev = bluetooth.async_ble_device_from_address(
            self.hass, clean_mac, connectable=True
        )
        if dev is not None:
            self._ble_device = dev
            return dev

        # 2. Fallback: non-connectable marked device
        dev_any = bluetooth.async_ble_device_from_address(
            self.hass, clean_mac, connectable=False
        )
        if dev_any is not None:
            self._ble_device = dev_any
            return dev_any

        # 3. Fallback: search all discovered service info
        for info in bluetooth.async_discovered_service_info(self.hass, connectable=False):
            if info.address.upper() == clean_mac:
                self._ble_device = info.device
                return info.device

        # 4. Fallback: cached device from previous advertisement
        if self._ble_device is not None:
            return self._ble_device

        _LOGGER.debug(
            "BLE device %s waiting for fresh advertisement from HA bluetooth scanner",
            self.mac,
        )
        return None

    async def _async_update_data(self) -> dict[str, Any]:
        """Periodic background refresh to sync full data."""
        if not self.is_connected and not self._is_connecting:
            await self.async_ensure_connected()

        if self.is_connected and self._client:
            try:
                cmd = build_query_full_data()
                await self._client.write_gatt_char(
                    WRITE_CHAR_UUID, cmd, response=True
                )
            except Exception as err:
                _LOGGER.debug(
                    "Error requesting full data from %s: %s", self.mac, err
                )

        return self.data

    async def async_ensure_connected(self) -> bool:
        """Ensure connection to the device and active notification subscription."""
        if self._unloaded:
            return False
        async with self._connect_lock:
            if self._unloaded or self.is_connected:
                return self.is_connected

            ble_device = self._get_ble_device()
            if not ble_device:
                _LOGGER.debug(
                    "BLE device %s not available to connect yet, scheduling retry in 5.0s",
                    self.mac,
                )
                self._schedule_reconnect(5.0)
                return False

            if self._retry_timer_handle is not None:
                self._retry_timer_handle.cancel()
                self._retry_timer_handle = None

            self._is_connecting = True
            # Clean up stale client instance before connecting
            if self._client is not None:
                try:
                    if self._client.is_connected:
                        await self._client.disconnect()
                except Exception:
                    pass
                self._client = None

            try:
                # 1. Close stale connection handles (vital for ESPHome BT Proxies)
                try:
                    from bleak_retry_connector import close_stale_connections_by_address
                    await close_stale_connections_by_address(self.mac)
                except Exception:
                    pass

                _LOGGER.info(
                    "Connecting to MIIGAN BLE device: %s via establish_connection",
                    self.mac,
                )
                client = await establish_connection(
                    BleakClientWithServiceCache,
                    ble_device,
                    self.device_name,
                    disconnected_callback=self._on_disconnected,
                    max_attempts=3,
                    use_services_cache=False,
                )

                # 2. Settle delay after connection before GATT setup (matches kkl_ble)
                # Gives ESPHome proxy and peripheral time to complete MTU exchange & conn param updates
                await asyncio.sleep(0.5)

                # 3. Subscribe to notifications
                await client.start_notify(NOTIFY_CHAR_UUID, self._on_notification)
                self._client = client
                self._connected = True
                self.async_update_listeners()
                self._async_sync_device_registry()
                _LOGGER.info(
                    "Connected and subscribed to %s successfully", self.mac
                )

                # 4. Settle delay after subscription before sending commands (matches kkl_ble)
                await asyncio.sleep(0.5)

                # 5. Request complete status from device
                cmd = build_query_full_data()
                await client.write_gatt_char(
                    WRITE_CHAR_UUID, cmd, response=True
                )
                self._consecutive_connect_failures = 0
                return True

            except (BleakError, asyncio.TimeoutError, Exception) as err:
                _LOGGER.warning(
                    "Failed to establish connection to %s: %s", self.mac, err
                )
                try:
                    from bleak_retry_connector import close_stale_connections_by_address
                    await close_stale_connections_by_address(self.mac)
                except Exception:
                    pass

                if self._client is not None:
                    try:
                        if self._client.is_connected:
                            await self._client.disconnect()
                    except Exception:
                        pass
                    self._client = None
                self._ble_device = None
                self._connected = False

                self._consecutive_connect_failures += 1
                if self.hass.is_running and self._consecutive_connect_failures <= 3:
                    retry_delay = 5.0 * self._consecutive_connect_failures
                    _LOGGER.debug(
                        "Scheduling fast connection retry (%d/3) in %.1fs for %s",
                        self._consecutive_connect_failures,
                        retry_delay,
                        self.mac,
                    )
                    self._schedule_reconnect(retry_delay)
                return False
            finally:
                self._is_connecting = False

    @callback
    def _on_disconnected(self, client: BleakClient) -> None:
        """Handle disconnection event."""
        _LOGGER.warning("Disconnected from MIIGAN BLE device: %s", self.mac)
        self._connected = False
        self._client = None
        self._ble_device = None
        self.async_update_listeners()

        try:
            from bleak_retry_connector import close_stale_connections_by_address
            self.hass.async_create_task(close_stale_connections_by_address(self.mac))
        except Exception:
            pass

        for cb in self._disconnect_callbacks:
            try:
                cb()
            except Exception:
                pass

        # Schedule automatic reconnection after 3 seconds if not unloaded
        if not self._unloaded:
            self._schedule_reconnect(3.0)

    def _async_sync_device_registry(self) -> None:
        """Update Home Assistant device registry with latest model, firmware version, and connections."""
        fw_version = self.data.get("firmware_version") or self.device.firmware_version
        dev_name = self.data.get("device_name") or self.device_name
        current_meta = (self.device.model, fw_version, dev_name)

        if self._synced_registry_meta == current_meta:
            return

        try:
            from homeassistant.helpers import device_registry as dr

            dev_reg = dr.async_get(self.hass)
            device_entry = None
            entry_id = getattr(self.config_entry, "entry_id", None) if self.config_entry else None
            if entry_id and hasattr(dev_reg, "async_get_device_by_identifier"):
                try:
                    device_entry = dev_reg.async_get_device_by_identifier((DOMAIN, self.mac), entry_id)
                except Exception:
                    device_entry = None
            if not device_entry:
                device_entry = dev_reg.async_get_device(identifiers={(DOMAIN, self.mac)})

            if device_entry:
                update_kwargs: dict[str, Any] = {
                    "model": self.device.model,
                }
                if fw_version:
                    update_kwargs["sw_version"] = str(fw_version)

                # Ensure Bluetooth connection (dr.CONNECTION_BLUETOOTH, mac) is present in device registry
                conn_bluetooth = (getattr(dr, "CONNECTION_BLUETOOTH", "bluetooth"), self.mac)
                if conn_bluetooth not in device_entry.connections:
                    try:
                        update_kwargs["merge_connections"] = {conn_bluetooth}
                    except Exception:
                        pass

                try:
                    dev_reg.async_update_device(device_entry.id, **update_kwargs)
                except TypeError:
                    update_kwargs.pop("merge_connections", None)
                    dev_reg.async_update_device(device_entry.id, **update_kwargs)

                # Clean up legacy 'mac' connection and ensure 'bluetooth' connection is present
                if any(c_type == "mac" for c_type, _ in device_entry.connections) or conn_bluetooth not in device_entry.connections:
                    new_conns = {
                        (c_type, c_id) for c_type, c_id in device_entry.connections if c_type != "mac"
                    }
                    new_conns.add(conn_bluetooth)
                    device_entry.connections = new_conns
                    if hasattr(dev_reg, "_async_schedule_save"):
                        try:
                            dev_reg._async_schedule_save()
                        except Exception:
                            pass

                self._synced_registry_meta = current_meta
                _LOGGER.debug(
                    "Synced device registry for %s: model=%s, sw_version=%s, connections=%s",
                    self.mac,
                    self.device.model,
                    fw_version,
                    device_entry.connections,
                )
        except Exception as err:
            _LOGGER.debug("Could not sync device registry for %s: %s", self.mac, err)

    def _on_notification(self, sender: Any, data: bytearray) -> None:
        """Handle incoming notification packet from device."""
        parsed = parse_response_packet(data)
        if not parsed:
            return

        cmd_id, val = parsed
        _LOGGER.debug(
            "Received packet from %s: Cmd=0x%02X Val=%s", self.mac, cmd_id, val
        )

        changed = self.device.process_incoming_packet(cmd_id, val, self.data)
        if changed:
            self._async_sync_device_registry()
            self.async_set_updated_data(self.data)

    async def async_send_command(self, packet: bytes) -> bool:
        """Send command packet to device with timeout protection."""
        if not self.is_connected:
            connected = await self.async_ensure_connected()
            if not connected:
                _LOGGER.warning(
                    "Cannot send command: %s is currently disconnected",
                    self.mac,
                )
                return False

        async with self._lock:
            if not self.is_connected or not self._client:
                _LOGGER.warning(
                    "Device %s disconnected before write", self.mac
                )
                return False

            try:
                async with asyncio.timeout(5.0):
                    await self._client.write_gatt_char(
                        WRITE_CHAR_UUID, packet, response=True
                    )
                    _LOGGER.debug(
                        "Successfully sent command %s to %s",
                        packet.hex().upper(),
                        self.mac,
                    )
                    return True
            except TimeoutError:
                _LOGGER.error(
                    "Timed out waiting to send command to %s", self.mac
                )
                return False
            except (BleakError, Exception) as err:
                _LOGGER.error("BLE write error on %s: %s", self.mac, err)
                return False

    async def async_unload(self) -> None:
        """Unload coordinator and clean up resources."""
        self._unloaded = True
        if self._retry_timer_handle is not None:
            self._retry_timer_handle.cancel()
            self._retry_timer_handle = None
        await self.async_disconnect()

    async def async_disconnect(self) -> None:
        """Disconnect BLE client."""
        async with self._connect_lock:
            self._connected = False
            if self._retry_timer_handle is not None:
                self._retry_timer_handle.cancel()
                self._retry_timer_handle = None
            if self._client and self._client.is_connected:
                try:
                    await self._client.stop_notify(NOTIFY_CHAR_UUID)
                except Exception:
                    pass
                try:
                    await self._client.disconnect()
                except Exception:
                    pass
            self._client = None
            self._ble_device = None
            self.async_update_listeners()
            if self._retry_timer_handle is not None:
                self._retry_timer_handle.cancel()
                self._retry_timer_handle = None
            try:
                from bleak_retry_connector import close_stale_connections_by_address
                await close_stale_connections_by_address(self.mac)
            except Exception:
                pass
