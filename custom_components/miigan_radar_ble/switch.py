"""Switch platform for MIIGAN Radar BLE."""

from __future__ import annotations

from typing import Any

from homeassistant.components.switch import (
    SwitchDeviceClass,
    SwitchEntity,
    SwitchEntityDescription,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DOMAIN
from .coordinator import MiiganDataUpdateCoordinator
from .entity import MiiganEntity
from .protocol import (
    GATE_DISTANCES,
    build_set_expect_switch,
    build_set_gates,
    build_set_radar_switch,
    build_set_storage_switch,
)

CORE_SWITCH_DESCRIPTIONS: tuple[SwitchEntityDescription, ...] = (
    SwitchEntityDescription(
        key="breaker_switch",
        translation_key="breaker_switch",
        device_class=SwitchDeviceClass.SWITCH,
        entity_category=EntityCategory.CONFIG,
        icon="mdi:progress-clock",
    ),
    SwitchEntityDescription(
        key="radar_switch",
        translation_key="radar_switch",
        device_class=SwitchDeviceClass.SWITCH,
        entity_category=EntityCategory.CONFIG,
        icon="mdi:radar",
    ),
    SwitchEntityDescription(
        key="storage_switch",
        translation_key="storage_switch",
        device_class=SwitchDeviceClass.SWITCH,
        entity_category=EntityCategory.CONFIG,
        icon="mdi:motion-sensor",
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up switches for MIIGAN Radar BLE."""
    coordinator: MiiganDataUpdateCoordinator = hass.data[DOMAIN][entry.entry_id]

    entities: list[SwitchEntity] = []

    # 1. Core device switches
    for description in CORE_SWITCH_DESCRIPTIONS:
        entities.append(MiiganCoreSwitch(coordinator, description))

    # 2. 10 independent distance range gate switches
    for gate_index, dist in enumerate(GATE_DISTANCES):
        entities.append(MiiganGateSwitch(coordinator, gate_index, dist))

    async_add_entities(entities)


class MiiganCoreSwitch(MiiganEntity, SwitchEntity):
    """MIIGAN core control switch entity."""

    entity_description: SwitchEntityDescription

    def __init__(
        self,
        coordinator: MiiganDataUpdateCoordinator,
        description: SwitchEntityDescription,
    ) -> None:
        """Initialize the switch."""
        super().__init__(coordinator, description.key)
        self.entity_description = description

    @property
    def is_on(self) -> bool:
        """Return True if switch is on."""
        return bool(self.coordinator.data.get(self.entity_description.key, False))

    async def async_turn_on(self, **kwargs: Any) -> None:
        """Turn the switch on."""
        key = self.entity_description.key
        if key == "breaker_switch":
            pkt = build_set_expect_switch(True)
        elif key == "radar_switch":
            pkt = build_set_radar_switch(True)
        elif key == "storage_switch":
            pkt = build_set_storage_switch(True)
        else:
            return

        success = await self.coordinator.async_send_command(pkt)
        if success:
            self.coordinator.data[key] = True
            self.async_write_ha_state()

    async def async_turn_off(self, **kwargs: Any) -> None:
        """Turn the switch off."""
        key = self.entity_description.key
        if key == "breaker_switch":
            pkt = build_set_expect_switch(False)
        elif key == "radar_switch":
            pkt = build_set_radar_switch(False)
        elif key == "storage_switch":
            pkt = build_set_storage_switch(False)
        else:
            return

        success = await self.coordinator.async_send_command(pkt)
        if success:
            self.coordinator.data[key] = False
            self.async_write_ha_state()


class MiiganGateSwitch(MiiganEntity, SwitchEntity):
    """MIIGAN individual distance gate switch."""

    _attr_entity_category = EntityCategory.CONFIG

    def __init__(
        self,
        coordinator: MiiganDataUpdateCoordinator,
        gate_index: int,
        distance_meters: float,
    ) -> None:
        """Initialize distance gate switch."""
        key = f"gate_{gate_index}_{str(distance_meters).replace('.', '_')}m"
        super().__init__(coordinator, key)
        self.gate_index = gate_index
        self.distance_meters = distance_meters
        self._attr_translation_key = "gate_switch"
        self._attr_translation_placeholders = {"distance": f"{distance_meters}m"}
        self._attr_icon = "mdi:map-marker-distance"

    @property
    def is_on(self) -> bool:
        """Return True if this gate is enabled."""
        gates = self.coordinator.data.get("gates", [])
        if len(gates) > self.gate_index:
            return bool(gates[self.gate_index] == 1)
        return False

    async def async_turn_on(self, **kwargs: Any) -> None:
        """Enable this distance gate."""
        await self._async_set_gate_state(True)

    async def async_turn_off(self, **kwargs: Any) -> None:
        """Disable this distance gate."""
        await self._async_set_gate_state(False)

    async def _async_set_gate_state(self, state: bool) -> None:
        """Update gates array and send packet."""
        current_gates = list(self.coordinator.data.get("gates", [0] * 10))
        while len(current_gates) < 10:
            current_gates.append(0)

        current_gates[self.gate_index] = 1 if state else 0
        pkt = build_set_gates(current_gates)

        success = await self.coordinator.async_send_command(pkt)
        if success:
            self.coordinator.data["gates"] = current_gates
            self.async_write_ha_state()
