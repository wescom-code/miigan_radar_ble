"""Button platform for MIIGAN Radar BLE."""

from __future__ import annotations

from homeassistant.components.button import ButtonEntity, ButtonEntityDescription
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DOMAIN
from .coordinator import MiiganDataUpdateCoordinator
from .entity import MiiganEntity
from .protocol import build_factory_reset, build_locate, build_query_full_data

BUTTON_DESCRIPTIONS: tuple[ButtonEntityDescription, ...] = (
    ButtonEntityDescription(
        key="locate",
        translation_key="locate",
        entity_category=EntityCategory.DIAGNOSTIC,
        icon="mdi:crosshairs-gps",
    ),
    ButtonEntityDescription(
        key="refresh_data",
        translation_key="refresh_data",
        entity_category=EntityCategory.DIAGNOSTIC,
        icon="mdi:refresh",
    ),
    ButtonEntityDescription(
        key="factory_reset",
        translation_key="factory_reset",
        entity_category=EntityCategory.CONFIG,
        icon="mdi:restore",
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up buttons for MIIGAN Radar BLE."""
    coordinator: MiiganDataUpdateCoordinator = hass.data[DOMAIN][entry.entry_id]

    async_add_entities(
        MiiganButton(coordinator, description)
        for description in BUTTON_DESCRIPTIONS
    )


class MiiganButton(MiiganEntity, ButtonEntity):
    """MIIGAN button entity."""

    entity_description: ButtonEntityDescription

    def __init__(
        self,
        coordinator: MiiganDataUpdateCoordinator,
        description: ButtonEntityDescription,
    ) -> None:
        """Initialize the button."""
        super().__init__(coordinator, description.key)
        self.entity_description = description

    async def async_press(self) -> None:
        """Handle button press."""
        key = self.entity_description.key
        if key == "locate":
            await self.coordinator.async_send_command(build_locate())
        elif key == "refresh_data":
            await self.coordinator.async_send_command(build_query_full_data())
        elif key == "factory_reset":
            await self.coordinator.async_send_command(build_factory_reset())
