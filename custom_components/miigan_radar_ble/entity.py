"""Base entity for MIIGAN Radar BLE integration."""

from __future__ import annotations

from homeassistant.helpers import device_registry as dr
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import MiiganDataUpdateCoordinator


class MiiganEntity(CoordinatorEntity[MiiganDataUpdateCoordinator]):
    """Base class for all MIIGAN entities."""

    _attr_has_entity_name = True

    def __init__(self, coordinator: MiiganDataUpdateCoordinator, key: str) -> None:
        """Initialize base entity."""
        super().__init__(coordinator)
        self.key = key
        self._attr_unique_id = f"{coordinator.mac}_{key}"

    @property
    def available(self) -> bool:
        """Return True if BLE client is actively connected."""
        return self.coordinator.is_connected

    @property
    def device_info(self) -> DeviceInfo:
        """Return device registry information."""
        return DeviceInfo(
            identifiers={(DOMAIN, self.coordinator.mac)},
            connections={(getattr(dr, "CONNECTION_BLUETOOTH", "bluetooth"), self.coordinator.mac)},
            name=self.coordinator.data.get("device_name") or self.coordinator.device_name,
            manufacturer="MIIGAN (覓感科技)",
            model=self.coordinator.device.model,
            sw_version=self.coordinator.data.get("firmware_version") or self.coordinator.device.firmware_version,
        )
