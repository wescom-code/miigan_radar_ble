"""Select platform for MIIGAN Radar BLE."""

from __future__ import annotations

from homeassistant.components.select import SelectEntity, SelectEntityDescription
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DOMAIN
from .coordinator import MiiganDataUpdateCoordinator
from .entity import MiiganEntity
from .protocol import (
    LIGHT_DELAY_PRESETS,
    STANDBY_TIME_PRESETS,
    build_set_duration_mode,
    build_set_light_delay,
    build_set_photosensitive,
    build_set_standby_time,
    build_set_work_mode,
)

WORK_MODE_MAPPING = {
    "radar_induction": 0,
    "fast_test": 1,
    "regular_control": 2,
}
WORK_MODE_REV_MAPPING = {v: k for k, v in WORK_MODE_MAPPING.items()}

DURATION_MODE_MAPPING = {
    "normally_off": 0,
    "normally_on": 1,
}
DURATION_MODE_REV_MAPPING = {v: k for k, v in DURATION_MODE_MAPPING.items()}

PHOTOSENSITIVE_MAPPING = {
    "dark": 0,
    "dim": 1,
    "bright": 2,
    "disabled": 3,
}
PHOTOSENSITIVE_REV_MAPPING = {v: k for k, v in PHOTOSENSITIVE_MAPPING.items()}


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up selects for MIIGAN Radar BLE."""
    coordinator: MiiganDataUpdateCoordinator = hass.data[DOMAIN][entry.entry_id]

    entities: list[SelectEntity] = [
        MiiganWorkModeSelect(coordinator),
        MiiganDurationModeSelect(coordinator),
        MiiganLightDelaySelect(coordinator),
        MiiganStandbyTimeSelect(coordinator),
        MiiganPhotosensitiveSelect(coordinator),
    ]

    async_add_entities(entities)


class MiiganWorkModeSelect(MiiganEntity, SelectEntity):
    """Working mode select entity."""

    _attr_entity_category = EntityCategory.CONFIG
    _attr_translation_key = "work_mode"
    _attr_options = ["radar_induction", "fast_test", "regular_control"]
    _attr_icon = "mdi:tune"

    def __init__(self, coordinator: MiiganDataUpdateCoordinator) -> None:
        """Initialize select."""
        super().__init__(coordinator, "work_mode")

    @property
    def current_option(self) -> str | None:
        """Return current option."""
        return self.coordinator.data.get("work_mode", "radar_induction")

    async def async_select_option(self, option: str) -> None:
        """Select an option."""
        if option in WORK_MODE_MAPPING:
            mode_code = WORK_MODE_MAPPING[option]
            pkt = build_set_work_mode(mode_code)
            success = await self.coordinator.async_send_command(pkt)
            if success:
                self.coordinator.data["work_mode"] = option
                self.async_write_ha_state()


class MiiganDurationModeSelect(MiiganEntity, SelectEntity):
    """Regular light control duration mode select entity."""

    _attr_entity_category = EntityCategory.CONFIG
    _attr_translation_key = "duration_mode"
    _attr_options = ["normally_off", "normally_on"]
    _attr_icon = "mdi:light-switch"

    def __init__(self, coordinator: MiiganDataUpdateCoordinator) -> None:
        """Initialize select."""
        super().__init__(coordinator, "duration_mode")

    @property
    def current_option(self) -> str | None:
        """Return current option."""
        return self.coordinator.data.get("duration_mode", "normally_off")

    async def async_select_option(self, option: str) -> None:
        """Select an option."""
        if option in DURATION_MODE_MAPPING:
            code = DURATION_MODE_MAPPING[option]
            pkt = build_set_duration_mode(code)
            success = await self.coordinator.async_send_command(pkt)
            if success:
                self.coordinator.data["duration_mode"] = option
                self.async_write_ha_state()


class MiiganLightDelaySelect(MiiganEntity, SelectEntity):
    """Light duration delay select entity."""

    _attr_entity_category = EntityCategory.CONFIG
    _attr_translation_key = "light_delay"
    _attr_options = [f"{s}s" for s in LIGHT_DELAY_PRESETS]
    _attr_icon = "mdi:timer-outline"

    def __init__(self, coordinator: MiiganDataUpdateCoordinator) -> None:
        """Initialize select."""
        super().__init__(coordinator, "light_delay")

    @property
    def current_option(self) -> str | None:
        """Return current option."""
        sec = self.coordinator.data.get("light_delay", 10)
        return f"{sec}s" if f"{sec}s" in self._attr_options else "10s"

    async def async_select_option(self, option: str) -> None:
        """Select an option."""
        try:
            sec = int(option.rstrip("s"))
        except ValueError:
            return

        pkt = build_set_light_delay(sec)
        success = await self.coordinator.async_send_command(pkt)
        if success:
            self.coordinator.data["light_delay"] = sec
            self.async_write_ha_state()


class MiiganStandbyTimeSelect(MiiganEntity, SelectEntity):
    """Standby duration select entity."""

    _attr_entity_category = EntityCategory.CONFIG
    _attr_translation_key = "standby_time"
    _attr_options = [f"{s}s" for s in STANDBY_TIME_PRESETS]
    _attr_icon = "mdi:timer-sand"

    def __init__(self, coordinator: MiiganDataUpdateCoordinator) -> None:
        """Initialize select."""
        super().__init__(coordinator, "standby_time")

    @property
    def current_option(self) -> str | None:
        """Return current option."""
        sec = self.coordinator.data.get("standby_time", 10)
        return f"{sec}s" if f"{sec}s" in self._attr_options else "10s"

    async def async_select_option(self, option: str) -> None:
        """Select an option."""
        try:
            sec = int(option.rstrip("s"))
        except ValueError:
            return

        pkt = build_set_standby_time(sec)
        success = await self.coordinator.async_send_command(pkt)
        if success:
            self.coordinator.data["standby_time"] = sec
            self.async_write_ha_state()


class MiiganPhotosensitiveSelect(MiiganEntity, SelectEntity):
    """Photosensitive mode select entity."""

    _attr_entity_category = EntityCategory.CONFIG
    _attr_translation_key = "photosensitive_mode"
    _attr_options = ["dark", "dim", "bright", "disabled"]
    _attr_icon = "mdi:brightness-auto"

    def __init__(self, coordinator: MiiganDataUpdateCoordinator) -> None:
        """Initialize select."""
        super().__init__(coordinator, "photosensitive_mode")

    @property
    def current_option(self) -> str | None:
        """Return current option."""
        return self.coordinator.data.get("photosensitive_mode", "dim")

    async def async_select_option(self, option: str) -> None:
        """Select an option."""
        if option in PHOTOSENSITIVE_MAPPING:
            code = PHOTOSENSITIVE_MAPPING[option]
            pkt = build_set_photosensitive(code)
            success = await self.coordinator.async_send_command(pkt)
            if success:
                self.coordinator.data["photosensitive_mode"] = option
                self.async_write_ha_state()
