"""The MIIGAN Radar BLE integration."""

from __future__ import annotations

import logging
from typing import Any

from homeassistant.components import bluetooth
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_MAC, CONF_NAME
from homeassistant.core import HomeAssistant

from .const import DOMAIN, PLATFORMS
from .coordinator import MiiganDataUpdateCoordinator

_LOGGER = logging.getLogger(__name__)


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Set up MIIGAN Radar BLE from a config entry."""
    hass.data.setdefault(DOMAIN, {})

    mac = entry.data[CONF_MAC]
    name = entry.data.get(CONF_NAME, f"MIIGAN Radar {mac[-5:]}")

    coordinator = MiiganDataUpdateCoordinator(hass, mac, name, entry=entry)

    # Register Bluetooth advertisement callback with ACTIVE scanning
    try:
        from homeassistant.components.bluetooth.match import (
            BluetoothCallbackMatcher,
        )
        matcher: Any = BluetoothCallbackMatcher(address=coordinator.mac)
    except (ImportError, TypeError):
        matcher = {"address": coordinator.mac}

    entry.async_on_unload(
        bluetooth.async_register_callback(
            hass,
            coordinator.handle_bluetooth_advertisement,
            matcher,
            bluetooth.BluetoothScanningMode.ACTIVE,
        )
    )

    # Initiate background connection
    await coordinator.async_setup()

    hass.data[DOMAIN][entry.entry_id] = coordinator

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)

    # Proactively sync device registry (connections & firmware version if available)
    coordinator._async_sync_device_registry()

    entry.async_on_unload(entry.add_update_listener(async_reload_entry))

    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unload a config entry."""
    unload_ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)

    coordinator: MiiganDataUpdateCoordinator = hass.data[DOMAIN].get(entry.entry_id)
    if coordinator:
        await coordinator.async_unload()

    if unload_ok:
        hass.data[DOMAIN].pop(entry.entry_id)

    return unload_ok


async def async_reload_entry(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Reload config entry when options change."""
    await hass.config_entries.async_reload(entry.entry_id)
