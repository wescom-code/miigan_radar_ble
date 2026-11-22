"""Binary sensor platform for MIIGAN Radar BLE."""

from __future__ import annotations

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
    BinarySensorEntityDescription,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DOMAIN
from .coordinator import MiiganDataUpdateCoordinator
from .entity import MiiganEntity

BINARY_SENSOR_DESCRIPTIONS: tuple[BinarySensorEntityDescription, ...] = (
    BinarySensorEntityDescription(
        key="presence",
        translation_key="presence",
        device_class=BinarySensorDeviceClass.OCCUPANCY,
    ),
    BinarySensorEntityDescription(
        key="motion",
        translation_key="motion",
        device_class=BinarySensorDeviceClass.MOTION,
    ),
    BinarySensorEntityDescription(
        key="connected",
        translation_key="connected",
        device_class=BinarySensorDeviceClass.CONNECTIVITY,
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up binary sensors for MIIGAN Radar BLE."""
    coordinator: MiiganDataUpdateCoordinator = hass.data[DOMAIN][entry.entry_id]

    async_add_entities(
        MiiganBinarySensor(coordinator, description)
        for description in BINARY_SENSOR_DESCRIPTIONS
    )


class MiiganBinarySensor(MiiganEntity, BinarySensorEntity):
    """MIIGAN binary sensor entity."""

    entity_description: BinarySensorEntityDescription

    def __init__(
        self,
        coordinator: MiiganDataUpdateCoordinator,
        description: BinarySensorEntityDescription,
    ) -> None:
        """Initialize the binary sensor."""
        super().__init__(coordinator, description.key)
        self.entity_description = description

    @property
    def is_on(self) -> bool:
        """Return true if the binary sensor is on."""
        if self.entity_description.key == "connected":
            return self.coordinator.is_connected
        return bool(self.coordinator.data.get(self.entity_description.key, False))

    @property
    def available(self) -> bool:
        """Return True if binary sensor is available."""
        # Connection status diagnostic entity is always available so it displays Off when disconnected
        if self.entity_description.key == "connected":
            return True
        return super().available
