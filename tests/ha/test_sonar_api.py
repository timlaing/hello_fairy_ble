"""Focused tests for the Sonar-driven api.py refactors."""

import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from bleak.backends.device import BLEDevice

from custom_components.ha_hello_fairy_ble.api import (
    POWER_ON_PACKET,
    HelloFairyAPI,
    HelloFairyConnectionPool,
    set_two_picture_animations_in_step,
)

from .conftest import CAPABILITIES

IN_STEP_FRAMES = [[[164] * 400, [60] * 400], [[1] * 400, [2] * 400]]
IN_STEP_PLAYBACK = ("animation", "blink", 30, 75)


def _verified_curtain(address, pool=None):
    api = HelloFairyAPI(BLEDevice(address, "Test curtain", {}), lambda: None, connection_pool=pool)
    characteristic = SimpleNamespace(
        handle=9,
        properties=["write-without-response", "write"],
        max_write_without_response_size=509,
    )
    writes = []

    async def write(uuid, packet, response):
        writes.append(packet)
        api._ack_event.set()

    client = SimpleNamespace(
        is_connected=True,
        mtu_size=512,
        _connected_scanner=SimpleNamespace(source="test-proxy"),
        services=SimpleNamespace(get_characteristic=lambda _: characteristic),
        clear_cache=AsyncMock(return_value=True),
        start_notify=AsyncMock(),
        disconnect=AsyncMock(),
        write_gatt_char=AsyncMock(side_effect=write),
    )
    api._client = client
    api.state = False
    api._verified_diy_client = client
    api._verified_diy_source = "test-proxy"
    api._info_client = client
    api._device_info = CAPABILITIES.copy()
    return api, client, writes


async def test_set_color_rgb_uses_color_value_without_brightness(api, client):
    api.state = True
    api.brightness = 42
    await api.set_color_rgb(255, 0, 0)
    assert api.brightness == 100
    assert api.hsv == (0, 100, 100)


async def test_set_color_rgb_keeps_cached_brightness_for_black(api, client):
    api.state = True
    api.brightness = 42
    await api.set_color_rgb(0, 0, 0)
    assert api.brightness == 42
    assert api.hsv == (0, 0, 42)


async def test_set_color_rgb_defaults_brightness_for_black(api, client):
    api.state = True
    api.brightness = None
    await api.set_color_rgb(0, 0, 0)
    assert api.brightness == 50
    assert api.hsv == (0, 0, 50)


async def test_set_frame_sends_power_on_packet_before_d0():
    api, _client, writes = _verified_curtain("AA:BB:CC:DD:EE:01")
    with patch("custom_components.ha_hello_fairy_ble.api.asyncio.sleep", AsyncMock()):
        await api.set_frame([0] * 400)
    assert writes[0] == POWER_ON_PACKET
    assert api.state is True


async def test_set_two_picture_animation_sends_power_on_packet_first():
    api, _client, writes = _verified_curtain("AA:BB:CC:DD:EE:01")
    with patch("custom_components.ha_hello_fairy_ble.api.asyncio.sleep", AsyncMock()):
        await api.set_two_picture_animation([[164] * 400, [60] * 400])
    assert writes[0] == POWER_ON_PACKET
    assert api.state is True


async def test_in_step_animation_sends_power_on_packet_to_each_curtain():
    pool = HelloFairyConnectionPool()
    a, _client_a, writes_a = _verified_curtain("AA:BB:CC:DD:EE:01", pool)
    b, _client_b, writes_b = _verified_curtain("AA:BB:CC:DD:EE:02", pool)
    real_sleep = asyncio.sleep

    async def no_wait(delay):
        await real_sleep(0)

    with patch("custom_components.ha_hello_fairy_ble.api.asyncio.sleep", no_wait):
        await set_two_picture_animations_in_step([a, b], IN_STEP_FRAMES, IN_STEP_PLAYBACK)
    assert writes_a[0] == POWER_ON_PACKET
    assert writes_b[0] == POWER_ON_PACKET
    assert a.state is True
    assert b.state is True
