"""Sensor platform for MIIGAN Radar BLE."""

from __future__ import annotations

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import UnitOfLength
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DOMAIN
from .coordinator import MiiganDataUpdateCoordinator
from .entity import MiiganEntity

SENSOR_DESCRIPTIONS: tuple[SensorEntityDescription, ...] = (
    SensorEntityDescription(
        key="presence_detail",
        translation_key="presence_detail",
        icon="mdi:human-greeting-proximity",
    ),
    SensorEntityDescription(
        key="distance",
        translation_key="distance",
        device_class=SensorDeviceClass.DISTANCE,
        native_unit_of_measurement=UnitOfLength.CENTIMETERS,
        state_class=SensorStateClass.MEASUREMENT,
        icon="mdi:arrow-expand-horizontal",
    ),
    SensorEntityDescription(
        key="ambient_light",
        translation_key="ambient_light",
        icon="mdi:theme-light-dark",
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up sensors for MIIGAN Radar BLE."""
    coordinator: MiiganDataUpdateCoordinator = hass.data[DOMAIN][entry.entry_id]

    async_add_entities(
        MiiganSensor(coordinator, description)
        for description in SENSOR_DESCRIPTIONS
    )


class MiiganSensor(MiiganEntity, SensorEntity):
    """MIIGAN sensor entity."""

    entity_description: SensorEntityDescription

    def __init__(
        self,
        coordinator: MiiganDataUpdateCoordinator,
        description: SensorEntityDescription,
    ) -> None:
        """Initialize the sensor."""
        super().__init__(coordinator, description.key)
        self.entity_description = description

    @property
    def native_value(self) -> str | int | float | None:
        """Return the state of the sensor."""
        return self.coordinator.data.get(self.entity_description.key)
