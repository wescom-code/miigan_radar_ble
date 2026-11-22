"""Packet encoding and decoding for MIIGAN Radar BLE protocol."""

from __future__ import annotations

import logging
from typing import Any

from .const import (
    CMD_AMBIENT_LIGHT_READ,
    CMD_CCT_RATIO_READ,
    CMD_CCT_RATIO_WRITE,
    CMD_DEVICE_NAME_READ,
    CMD_DEVICE_NAME_WRITE,
    CMD_DISTANCE_READ,
    CMD_DURATION_MODE_READ,
    CMD_DURATION_MODE_WRITE,
    CMD_EXPECT_SWITCH_READ,
    CMD_EXPECT_SWITCH_WRITE,
    CMD_FACTORY_RESET,
    CMD_FIRMWARE_VERSION_READ,
    CMD_FULL_DATA,
    CMD_GATES_READ,
    CMD_GATES_WRITE,
    CMD_LIGHT_DELAY_READ,
    CMD_LIGHT_DELAY_WRITE,
    CMD_LOCATE,
    CMD_OCCUPIED_BRIGHTNESS_READ,
    CMD_OCCUPIED_BRIGHTNESS_WRITE,
    CMD_PHOTOSENSITIVE_READ,
    CMD_PHOTOSENSITIVE_WRITE,
    CMD_PRESENCE_READ,
    CMD_RADAR_SWITCH_READ,
    CMD_RADAR_SWITCH_WRITE,
    CMD_SENSITIVITY_READ,
    CMD_SENSITIVITY_WRITE,
    CMD_STANDBY_BRIGHTNESS_READ,
    CMD_STANDBY_BRIGHTNESS_WRITE,
    CMD_STANDBY_TIME_READ,
    CMD_STANDBY_TIME_WRITE,
    CMD_STORAGE_SWITCH_READ,
    CMD_STORAGE_SWITCH_WRITE,
    CMD_UNOCCUPIED_BRIGHTNESS_READ,
    CMD_UNOCCUPIED_BRIGHTNESS_WRITE,
    CMD_WORK_MODE_READ,
    CMD_WORK_MODE_WRITE,
    HEADER_REQUEST,
    HEADER_RESPONSE,
)
from .crc import append_checksum, verify_checksum

_LOGGER = logging.getLogger(__name__)


def build_packet(cmd_id: int, payload: bytes | bytearray = b"") -> bytes:
    """Build a complete request packet with 0x58 header, length, and checksum."""
    raw = bytes([HEADER_REQUEST, cmd_id, len(payload)]) + bytes(payload)
    return append_checksum(raw)


def build_query_full_data() -> bytes:
    """Build query full data packet (58 6A 01 00)."""
    return build_packet(CMD_FULL_DATA, b"\x00")


def build_locate() -> bytes:
    """Build locate / find device packet (58 6D 01 01)."""
    return build_packet(CMD_LOCATE, b"\x01")


def build_factory_reset() -> bytes:
    """Build factory reset packet (58 08 01 00)."""
    return build_packet(CMD_FACTORY_RESET, b"\x00")


def build_set_work_mode(mode: int) -> bytes:
    """Build set work mode packet (58 69 01 0{mode})."""
    return build_packet(CMD_WORK_MODE_WRITE, bytes([mode & 0xFF]))


def build_set_duration_mode(mode: int) -> bytes:
    """Build set regular light control duration mode packet (58 70 01 0{mode})."""
    return build_packet(CMD_DURATION_MODE_WRITE, bytes([mode & 0xFF]))


def build_set_expect_switch(state: bool) -> bytes:
    """Build set breaker / induction relay switch packet (58 72 01 01/00)."""
    return build_packet(CMD_EXPECT_SWITCH_WRITE, b"\x01" if state else b"\x00")


def build_set_radar_switch(state: bool) -> bytes:
    """Build set radar switch packet (58 D1 01 01/00)."""
    return build_packet(CMD_RADAR_SWITCH_WRITE, b"\x01" if state else b"\x00")


def build_set_storage_switch(state: bool) -> bytes:
    """Build set power-off memory / storage switch packet (58 68 01 01/00)."""
    return build_packet(CMD_STORAGE_SWITCH_WRITE, b"\x01" if state else b"\x00")


def build_set_gates(gates: list[int | bool]) -> bytes:
    """Build set detection range 10 gates packet (58 71 0A ...)."""
    clamped = [(1 if g else 0) for g in gates[:10]]
    while len(clamped) < 10:
        clamped.append(0)
    return build_packet(CMD_GATES_WRITE, bytes(clamped))


def build_set_sensitivity(level: int) -> bytes:
    """Build set sensitivity packet (58 7E 01 {level}). Level is 1-10."""
    clamped = max(1, min(10, level))
    return build_packet(CMD_SENSITIVITY_WRITE, bytes([clamped]))


def build_set_light_delay(seconds: int) -> bytes:
    """Build set light duration delay packet (58 04 02 {seconds_le})."""
    sec_bytes = seconds.to_bytes(2, byteorder="little")
    return build_packet(CMD_LIGHT_DELAY_WRITE, sec_bytes)


def build_set_standby_brightness(percent: int) -> bytes:
    """Build set standby brightness packet (58 73 01 {percent})."""
    clamped = max(0, min(100, percent))
    return build_packet(CMD_STANDBY_BRIGHTNESS_WRITE, bytes([clamped]))


def build_set_standby_time(seconds: int) -> bytes:
    """Build set standby duration packet (58 74 02 {seconds_le})."""
    sec_bytes = seconds.to_bytes(2, byteorder="little")
    return build_packet(CMD_STANDBY_TIME_WRITE, sec_bytes)


def build_set_photosensitive(mode: int) -> bytes:
    """Build set photosensitive mode packet (58 7A 01 {mode})."""
    return build_packet(CMD_PHOTOSENSITIVE_WRITE, bytes([mode & 0xFF]))


def build_set_device_name(name: str) -> bytes:
    """Build set device name packet (58 6E {len} {name_ascii} 00)."""
    raw_name = name.encode("ascii", errors="ignore")[:20] + b"\x00"
    return build_packet(CMD_DEVICE_NAME_WRITE, raw_name)


def parse_response_packet(data: bytes | bytearray) -> tuple[int, Any] | None:
    """Parse incoming notification packet starting with 0x59.

    Returns (cmd_id, parsed_value) or None if packet is invalid.
    """
    if len(data) < 4:
        return None

    if data[0] != HEADER_RESPONSE:
        return None

    cmd_id = data[1]
    data_len = data[2]

    # Verify length and checksum
    # Expected length: 1(header) + 1(cmd) + 1(len) + data_len + 2(checksum)
    expected_len = 3 + data_len + 2
    if len(data) < expected_len:
        # Sometimes packet arrives slightly short or truncated, try parsing payload
        payload = data[3 : 3 + data_len]
    else:
        payload = data[3 : 3 + data_len]
        if not verify_checksum(data[:expected_len]):
            _LOGGER.debug("Checksum mismatch in packet: %s", data.hex())

    # Decode payload according to cmd_id
    if cmd_id == CMD_PRESENCE_READ:
        # 0x60: 00=unoccupied, 01=motion, 02=stationary
        val = payload[0] if payload else 0
        mapping = {0: "unoccupied", 1: "motion", 2: "stationary"}
        return (cmd_id, mapping.get(val, "unoccupied"))

    if cmd_id == CMD_DISTANCE_READ:
        # 0x6B: 2 bytes little endian, distance in cm
        if len(payload) >= 2:
            distance = int.from_bytes(payload[:2], byteorder="little")
            return (cmd_id, distance)
        return (cmd_id, 0)

    if cmd_id == CMD_AMBIENT_LIGHT_READ:
        # 0x7C: 00=dark, 01=dim, 02=bright
        val = payload[0] if payload else 0
        mapping = {0: "dark", 1: "dim", 2: "bright"}
        return (cmd_id, mapping.get(val, "dark"))

    if cmd_id == CMD_WORK_MODE_READ:
        # 0x67: 0=radar_induction, 1=fast_test, 2=regular_control
        val = payload[0] if payload else 0
        mapping = {0: "radar_induction", 1: "fast_test", 2: "regular_control"}
        return (cmd_id, mapping.get(val, "radar_induction"))

    if cmd_id == CMD_DURATION_MODE_READ:
        # 0x7D: 0=normally_off, 1=normally_on
        val = payload[0] if payload else 0
        mapping = {0: "normally_off", 1: "normally_on"}
        return (cmd_id, mapping.get(val, "normally_off"))

    if cmd_id == CMD_EXPECT_SWITCH_READ:
        # 0x77: 01=on, 00=off
        val = payload[0] if payload else 0
        return (cmd_id, val == 1)

    if cmd_id == CMD_RADAR_SWITCH_READ:
        # 0xD0: 01=on, 00=off
        val = payload[0] if payload else 0
        return (cmd_id, val == 1)

    if cmd_id == CMD_STORAGE_SWITCH_READ:
        # 0xBB: 01=on, 00=off
        val = payload[0] if payload else 0
        return (cmd_id, val == 1)

    if cmd_id == CMD_GATES_READ:
        # 0x76: 10 bytes, each byte 01=enabled, 00=disabled
        gates = [1 if b == 1 else 0 for b in payload[:10]]
        while len(gates) < 10:
            gates.append(0)
        return (cmd_id, gates)

    if cmd_id == CMD_SENSITIVITY_READ:
        # 0x7F: 1 byte, 1-10
        val = payload[0] if payload else 1
        return (cmd_id, max(1, min(10, val)))

    if cmd_id == CMD_OCCUPIED_BRIGHTNESS_READ:
        # 0xB6: 1 byte, 0-100%
        val = payload[0] if payload else 100
        return (cmd_id, val)

    if cmd_id == CMD_UNOCCUPIED_BRIGHTNESS_READ:
        # 0xB7: 1 byte, 0-100%
        val = payload[0] if payload else 0
        return (cmd_id, val)

    if cmd_id == CMD_CCT_RATIO_READ:
        # 0xBA: 2 bytes (cold, warm)
        if len(payload) >= 2:
            return (cmd_id, (payload[0], payload[1]))
        return (cmd_id, (50, 50))

    if cmd_id == CMD_LIGHT_DELAY_READ:
        # 0x05: 2 bytes little endian (seconds)
        if len(payload) >= 2:
            sec = int.from_bytes(payload[:2], byteorder="little")
            return (cmd_id, sec)
        return (cmd_id, 10)

    if cmd_id == CMD_STANDBY_BRIGHTNESS_READ:
        # 0x78: 1 byte, 0-100%
        val = payload[0] if payload else 30
        return (cmd_id, val)

    if cmd_id == CMD_STANDBY_TIME_READ:
        # 0x79: 2 bytes little endian (seconds)
        if len(payload) >= 2:
            sec = int.from_bytes(payload[:2], byteorder="little")
            return (cmd_id, sec)
        return (cmd_id, 10)

    if cmd_id == CMD_PHOTOSENSITIVE_READ:
        # 0x7B: 0=dark, 1=dim, 2=bright, 3=disabled
        val = payload[0] if payload else 1
        mapping = {0: "dark", 1: "dim", 2: "bright", 3: "disabled"}
        return (cmd_id, mapping.get(val, "dim"))

    if cmd_id == CMD_DEVICE_NAME_READ:
        # 0x6F: ASCII string, zero-padded
        name = payload.split(b"\x00")[0].decode("ascii", errors="ignore").strip()
        return (cmd_id, name)

    if cmd_id == CMD_FIRMWARE_VERSION_READ:
        # 0x75: ASCII string
        ver = payload.split(b"\x00")[0].decode("ascii", errors="ignore").strip()
        return (cmd_id, ver)

    # Generic command ACKs (0x6A, 0x69, 0x70, 0x72, 0xD1, 0x68, 0x71, 0x7E, 0x04, etc.)
    status_byte = payload[0] if payload else 0
    return (cmd_id, {"status": status_byte, "success": (status_byte == 0)})
