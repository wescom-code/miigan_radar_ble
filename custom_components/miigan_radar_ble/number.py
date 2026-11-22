"""Number platform for MIIGAN Radar BLE."""

from __future__ import annotations

from homeassistant.components.number import NumberEntity, NumberEntityDescription
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import EntityCategory, PERCENTAGE
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DOMAIN
from .coordinator import MiiganDataUpdateCoordinator
from .entity import MiiganEntity
from .protocol import build_set_sensitivity, build_set_standby_brightness


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up numbers for MIIGAN Radar BLE."""
    coordinator: MiiganDataUpdateCoordinator = hass.data[DOMAIN][entry.entry_id]

    entities: list[NumberEntity] = [
        MiiganSensitivityNumber(coordinator),
        MiiganStandbyBrightnessNumber(coordinator),
    ]

    async_add_entities(entities)


class MiiganSensitivityNumber(MiiganEntity, NumberEntity):
    """Sensitivity setting entity."""

    _attr_entity_category = EntityCategory.CONFIG
    _attr_translation_key = "sensitivity"
    _attr_native_min_value = 1
    _attr_native_max_value = 10
    _attr_native_step = 1
    _attr_icon = "mdi:tune-vertical"

    def __init__(self, coordinator: MiiganDataUpdateCoordinator) -> None:
        """Initialize number."""
        super().__init__(coordinator, "sensitivity")

    @property
    def native_value(self) -> float | None:
        """Return current sensitivity."""
        return float(self.coordinator.data.get("sensitivity", 6))

    async def async_set_native_value(self, value: float) -> None:
        """Set sensitivity value."""
        int_val = int(value)
        pkt = build_set_sensitivity(int_val)
        success = await self.coordinator.async_send_command(pkt)
        if success:
            self.coordinator.data["sensitivity"] = int_val
            self.async_write_ha_state()


class MiiganStandbyBrightnessNumber(MiiganEntity, NumberEntity):
    """Standby brightness setting entity."""

    _attr_entity_category = EntityCategory.CONFIG
    _attr_translation_key = "standby_brightness"
    _attr_native_min_value = 0
    _attr_native_max_value = 100
    _attr_native_step = 1
    _attr_native_unit_of_measurement = PERCENTAGE
    _attr_icon = "mdi:brightness-5"

    def __init__(self, coordinator: MiiganDataUpdateCoordinator) -> None:
        """Initialize number."""
        super().__init__(coordinator, "standby_brightness")

    @property
    def native_value(self) -> float | None:
        """Return current standby brightness."""
        return float(self.coordinator.data.get("standby_brightness", 30))

    async def async_set_native_value(self, value: float) -> None:
        """Set standby brightness."""
        int_val = int(value)
        pkt = build_set_standby_brightness(int_val)
        success = await self.coordinator.async_send_command(pkt)
        if success:
            self.coordinator.data["standby_brightness"] = int_val
            self.async_write_ha_state()
