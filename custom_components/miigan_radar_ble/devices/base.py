"""Base device profile definition for MIIGAN devices."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any


class MiiganDeviceBase(ABC):
    """Abstract base class for all MIIGAN BLE device profiles."""

    def __init__(self, mac_address: str, device_name: str = "MIIGAN Device") -> None:
        """Initialize the device profile."""
        self.mac_address = mac_address
        self.device_name = device_name
        self.firmware_version: str | None = None
        self.model: str = "Unknown"

    @property
    @abstractmethod
    def supported_platforms(self) -> list[str]:
        """Return list of supported HA platforms (e.g. ['binary_sensor', 'sensor', 'switch', ...])."""

    @abstractmethod
    def process_incoming_packet(
        self, cmd_id: int, value: Any, state: dict[str, Any]
    ) -> bool:
        """Process a decoded command and update internal device state dictionary.

        Returns True if state changed, False otherwise.
        """
