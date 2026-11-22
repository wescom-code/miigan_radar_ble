"""Device profile registry for MIIGAN BLE."""

from __future__ import annotations

from .base import MiiganDeviceBase
from .radar_breaker import MiiganRadarBreakerDevice


def get_device_handler(
    mac_address: str, device_name: str | None = None
) -> MiiganDeviceBase:
    """Device profile factory.

    Resolves device handler based on device name or model signature.
    Defaults to MiiganRadarBreakerDevice.
    """
    name = device_name or "MS_BLE"
    # Future models can be registered here:
    # if name.startswith("MS_LIGHT"):
    #     return MiiganRadarLightDevice(mac_address, name)

    return MiiganRadarBreakerDevice(mac_address, name)


__all__ = ["MiiganDeviceBase", "MiiganRadarBreakerDevice", "get_device_handler"]
