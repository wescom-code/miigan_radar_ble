"""Config flow for MIIGAN Radar BLE integration."""

from __future__ import annotations

import logging
from typing import Any

import voluptuous as vol

from homeassistant import config_entries
from homeassistant.components.bluetooth import (
    BluetoothServiceInfoBleak,
    async_discovered_service_info,
)
from homeassistant.const import CONF_MAC, CONF_NAME
from homeassistant.core import callback
from homeassistant.data_entry_flow import FlowResult

from .const import DOMAIN, SERVICE_UUID

_LOGGER = logging.getLogger(__name__)


class MiiganConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Handle a config flow for MIIGAN Radar BLE."""

    VERSION = 1

    def __init__(self) -> None:
        """Initialize flow."""
        self._discovered_device: BluetoothServiceInfoBleak | None = None
        self._discovered_devices: dict[str, BluetoothServiceInfoBleak] = {}

    async def async_step_bluetooth(
        self, discovery_info: BluetoothServiceInfoBleak
    ) -> FlowResult:
        """Handle bluetooth discovery."""
        await self.async_set_unique_id(discovery_info.address.upper())
        self._abort_if_unique_id_configured()

        self._discovered_device = discovery_info
        name = discovery_info.name or "MS_BLE"
        self.context["title_placeholders"] = {"name": name, "mac": discovery_info.address}

        return await self.async_step_bluetooth_confirm()

    async def async_step_bluetooth_confirm(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Confirm discovery."""
        assert self._discovered_device is not None

        if user_input is not None:
            name = self._discovered_device.name or "MIIGAN Radar"
            return self.async_create_entry(
                title=name,
                data={
                    CONF_MAC: self._discovered_device.address.upper(),
                    CONF_NAME: name,
                },
            )

        self._set_confirm_only()
        return self.async_show_form(
            step_id="bluetooth_confirm",
            description_placeholders={
                "name": self._discovered_device.name or "MS_BLE",
                "mac": self._discovered_device.address,
            },
        )

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Handle manual user initiation."""
        errors: dict[str, str] = {}

        if user_input is not None:
            mac = user_input[CONF_MAC].strip().upper()
            await self.async_set_unique_id(mac)
            self._abort_if_unique_id_configured()

            name = user_input.get(CONF_NAME) or f"MIIGAN Radar {mac[-5:]}"
            return self.async_create_entry(
                title=name,
                data={
                    CONF_MAC: mac,
                    CONF_NAME: name,
                },
            )

        # Scan for discovered devices
        current_devices = async_discovered_service_info(self.hass)
        device_choices: dict[str, str] = {}
        for info in current_devices:
            name = info.name or ""
            is_miigan = (
                SERVICE_UUID.lower() in [u.lower() for u in info.service_uuids]
                or name.startswith("MS_BLE")
                or "miigan" in name.lower()
            )
            if is_miigan:
                device_choices[info.address.upper()] = f"{name} ({info.address})"

        schema: dict[Any, Any] = {}
        if device_choices:
            schema[vol.Required(CONF_MAC)] = vol.In(device_choices)
        else:
            schema[vol.Required(CONF_MAC)] = str

        schema[vol.Optional(CONF_NAME)] = str

        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema(schema),
            errors=errors,
        )

    @staticmethod
    @callback
    def async_get_options_flow(
        config_entry: config_entries.ConfigEntry,
    ) -> config_entries.OptionsFlow:
        """Create the options flow."""
        # Note: In HA 2024.12+, OptionsFlow.config_entry is read-only.
        # NEVER pass config_entry to constructor!
        return MiiganOptionsFlow()


class MiiganOptionsFlow(config_entries.OptionsFlow):
    """Handle options flow for MIIGAN Radar BLE."""

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Manage options."""
        # Directly access self.config_entry here without declaring __init__!
        if user_input is not None:
            return self.async_create_entry(title="", data=user_input)

        current_poll = self.config_entry.options.get("poll_interval", 60)

        schema = vol.Schema(
            {
                vol.Optional("poll_interval", default=current_poll): vol.All(
                    int, vol.Range(min=10, max=300)
                ),
            }
        )

        return self.async_show_form(step_id="init", data_schema=schema)
