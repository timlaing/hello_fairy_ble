"""Focused regressions for the decomposed NativeControls.set_native helpers."""

from unittest.mock import AsyncMock, patch

import pytest

from custom_components.ha_hello_fairy_ble.native_effects import build_music_command
from custom_components.ha_hello_fairy_ble.pixel_protocol import build_packet

from .conftest import INFO_PACKET, STATUS_PACKET


async def test_music_packet_builder_forces_auto_color_for_mode_1(api):
    payload = {
        "mode": 1,
        "auto_color": False,
        "sensitivity": 50,
        "brightness": 80,
        "hue": 120,
        "saturation": 100,
    }
    packet = api._build_native_packet("music", payload)
    assert payload["auto_color"] is True
    assert packet == build_music_command(
        mode=1, sensitivity=50, brightness=80, hue=120, saturation=100, auto=True
    )
    assert api._build_native_packet("unknown", {}) is None


async def test_set_native_rejects_inspect_before_connecting(api):
    with patch.object(api, "_ensure_connected", AsyncMock()) as connect:
        with pytest.raises(ValueError, match="Unsupported native action"):
            await api.set_native("inspect", {})
    connect.assert_not_awaited()


async def test_scene_speed_requires_built_in_scene_before_write(api, client):
    await api._handle_notification(None, bytearray(INFO_PACKET))
    api._native_speed = 50

    async def write(uuid, packet, response):
        if packet[1] == 0:
            await api._handle_notification(None, bytearray(INFO_PACKET))
        elif packet[1] == 1:
            await api._handle_notification(None, bytearray(STATUS_PACKET))

    client.write_gatt_char.side_effect = write
    with pytest.raises(ValueError, match="built-in scene"):
        await api.set_native("scene_speed", {"speed": 70})
    assert all(
        not (c.args[1][1] == 12 and c.args[1][2]) for c in client.write_gatt_char.await_args_list
    )


async def test_scene_speed_readback_mismatch_is_not_success(api, client):
    await api._handle_notification(None, bytearray(INFO_PACKET))
    api._native_speed = 50

    async def write(uuid, packet, response):
        if packet[1] == 0:
            await api._handle_notification(None, bytearray(INFO_PACKET))
        elif packet[1] == 1:
            scene = bytearray(STATUS_PACKET[3:-1])
            scene[5] = 41
            await api._handle_notification(None, bytearray(build_packet(1, scene)))
        elif packet[1] == 12 and not packet[2]:
            await api._handle_notification(None, bytearray(build_packet(12, [50])))

    client.write_gatt_char.side_effect = write
    with pytest.raises(ValueError, match="Scene-speed readback differs"):
        await api.set_native("scene_speed", {"speed": 70})
