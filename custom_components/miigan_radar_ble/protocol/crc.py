"""Checksum calculation and validation for MIIGAN Radar BLE protocol."""

from __future__ import annotations


def calculate_checksum(data: bytes | bytearray) -> int:
    """Calculate 16-bit cumulative sum checksum.

    Sums all bytes in data and masks with 0xFFFF.
    """
    return sum(data) & 0xFFFF


def append_checksum(data: bytes | bytearray) -> bytes:
    """Append 16-bit checksum in little-endian byte order to the packet."""
    checksum = calculate_checksum(data)
    # Little-endian: low byte first, high byte second
    return bytes(data) + bytes([checksum & 0xFF, (checksum >> 8) & 0xFF])


def verify_checksum(packet: bytes | bytearray) -> bool:
    """Verify whether the packet has a valid 16-bit little-endian checksum.

    The packet must have at least 3 bytes (payload + 2-byte checksum).
    """
    if len(packet) < 3:
        return False
    payload = packet[:-2]
    expected_checksum = packet[-2] | (packet[-1] << 8)
    return calculate_checksum(payload) == expected_checksum
