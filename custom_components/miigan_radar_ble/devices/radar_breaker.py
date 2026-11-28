"""24GHz mmWave Radar Breaker device profile (MS_BLE)."""

from __future__ import annotations

import logging
from typing import Any

from ..protocol.const import (
    CMD_AMBIENT_LIGHT_READ,
    CMD_DEVICE_NAME_READ,
    CMD_DISTANCE_READ,
    CMD_DURATION_MODE_READ,
    CMD_EXPECT_SWITCH_READ,
    CMD_FIRMWARE_VERSION_READ,
    CMD_GATES_READ,
    CMD_LIGHT_DELAY_READ,
    CMD_PHOTOSENSITIVE_READ,
    CMD_PRESENCE_READ,
    CMD_RADAR_SWITCH_READ,
    CMD_SENSITIVITY_READ,
    CMD_STANDBY_BRIGHTNESS_READ,
    CMD_STANDBY_TIME_READ,
    CMD_STORAGE_SWITCH_READ,
    CMD_WORK_MODE_READ,
)
from .base import MiiganDeviceBase

_LOGGER = logging.getLogger(__name__)


class MiiganRadarBreakerDevice(MiiganDeviceBase):
    """Device profile for MIIGAN 24G mmWave Human Presence Breaker (MS_BLE)."""

    def __init__(self, mac_address: str, device_name: str = "MS_BLE_123") -> None:
        """Initialize the radar breaker profile."""
        super().__init__(mac_address, device_name)
        self.model = "24G mmWave Radar Breaker"

    @property
    def supported_platforms(self) -> list[str]:
        """Return list of supported HA platforms."""
        return ["binary_sensor", "sensor", "switch", "select", "number", "button"]

    def process_incoming_packet(
        self, cmd_id: int, value: Any, state: dict[str, Any]
    ) -> bool:
        """Process a decoded command and update device state."""
        changed = False

        if cmd_id == CMD_PRESENCE_READ:
            # value is "unoccupied", "motion", or "stationary"
            detail = str(value)
            is_present = detail in ("motion", "stationary")
            is_moving = detail == "motion"

            if state.get("presence") != is_present:
                state["presence"] = is_present
                changed = True
            if state.get("motion") != is_moving:
                state["motion"] = is_moving
                changed = True
            if state.get("presence_detail") != detail:
                state["presence_detail"] = detail
                changed = True
            if not is_present and state.get("distance") != 0:
                # Immediately zero out distance on unoccupied to avoid waiting for delayed 0x6B push
                state["distance"] = 0
                changed = True

        elif cmd_id == CMD_DISTANCE_READ:
            if state.get("distance") != value:
                state["distance"] = value
                changed = True

        elif cmd_id == CMD_AMBIENT_LIGHT_READ:
            if state.get("ambient_light") != value:
                state["ambient_light"] = value
                changed = True

        elif cmd_id == CMD_EXPECT_SWITCH_READ:
            if state.get("breaker_switch") != value:
                state["breaker_switch"] = value
                changed = True

        elif cmd_id == CMD_RADAR_SWITCH_READ:
            if state.get("radar_switch") != value:
                state["radar_switch"] = value
                changed = True

        elif cmd_id == CMD_STORAGE_SWITCH_READ:
            if state.get("storage_switch") != value:
                state["storage_switch"] = value
                changed = True

        elif cmd_id == CMD_GATES_READ:
            # value is list of 10 ints (0 or 1)
            if state.get("gates") != value:
                state["gates"] = list(value)
                changed = True

        elif cmd_id == CMD_WORK_MODE_READ:
            if state.get("work_mode") != value:
                state["work_mode"] = value
                changed = True

        elif cmd_id == CMD_DURATION_MODE_READ:
            if state.get("duration_mode") != value:
                state["duration_mode"] = value
                changed = True

        elif cmd_id == CMD_LIGHT_DELAY_READ:
            if state.get("light_delay") != value:
                state["light_delay"] = value
                changed = True

        elif cmd_id == CMD_STANDBY_TIME_READ:
            if state.get("standby_time") != value:
                state["standby_time"] = value
                changed = True

        elif cmd_id == CMD_PHOTOSENSITIVE_READ:
            if state.get("photosensitive_mode") != value:
                state["photosensitive_mode"] = value
                changed = True

        elif cmd_id == CMD_SENSITIVITY_READ:
            if state.get("sensitivity") != value:
                state["sensitivity"] = value
                changed = True

        elif cmd_id == CMD_STANDBY_BRIGHTNESS_READ:
            if state.get("standby_brightness") != value:
                state["standby_brightness"] = value
                changed = True

        elif cmd_id == CMD_DEVICE_NAME_READ:
            if value and state.get("device_name") != value:
                state["device_name"] = value
                self.device_name = value
                changed = True

        elif cmd_id == CMD_FIRMWARE_VERSION_READ:
            if value and state.get("firmware_version") != value:
                state["firmware_version"] = value
                self.firmware_version = value
                changed = True

        return changed
