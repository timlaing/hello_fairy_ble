"""Focused tests for the Sonar-driven api.py refactors."""

import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

import pytest
from bleak import BleakError
from bleak.backends.device import BLEDevice

from custom_components.ha_hello_fairy_ble.api import (
    POWER_ON_PACKET,
    HelloFairyAPI,
    HelloFairyConnectionPool,
    InStepUploadUnavailable,
    set_two_picture_animations_in_step,
)
from custom_components.ha_hello_fairy_ble.pixel_protocol import build_packet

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


async def test_ack_with_wrong_prefix_does_not_satisfy_waiter(api, client):
    api._ack_event.clear()
    api._handle_notification(None, bytearray([187, 2, 0, 0]))
    assert not api._ack_event.is_set()


async def test_ack_with_bad_checksum_does_not_satisfy_waiter(api, client):
    api._ack_event.clear()
    api._handle_notification(None, bytearray([170, 2, 0, 0]))
    assert not api._ack_event.is_set()


async def test_flip_and_remote_replies_update_state(api, client):
    api._handle_notification(None, bytearray(bytes.fromhex("aae001018c")))
    assert api.flip_enabled is True
    assert api._flip_event.is_set()
    api._handle_notification(None, bytearray(bytes.fromhex("aa0f0100ba")))
    assert api.remote_enabled is False
    assert api._remote_event.is_set()


async def test_color_mode_status_report_updates_hsv(api, client):
    packet = build_packet(1, [0, 0, 0, 1, 1, 0, 120, 3, 232, 1, 244])
    api._handle_notification(None, bytearray(packet))
    assert api.hsv == (120, 100, 50)
    assert api.color == (0, 128, 0)
    assert api.current_preset is None
    assert api.brightness == 50


async def test_slot_wait_expires_with_past_deadline(api):
    pool = HelloFairyConnectionPool()
    deadline = asyncio.get_running_loop().time() - 1.0
    expired = await pool._wait_for_slot_or_expire(deadline, 2, api)
    assert expired is True
    assert api in pool._connecting


async def test_slot_wait_times_out_without_expiring(api):
    pool = HelloFairyConnectionPool()
    deadline = asyncio.get_running_loop().time() + 0.01
    expired = await pool._wait_for_slot_or_expire(deadline, 2, api)
    assert expired is False
    assert api not in pool._connecting


async def test_evict_idle_peers_acquires_immediately_when_slot_free():
    pool = HelloFairyConnectionPool()
    requester, _client, _writes = _verified_curtain("AA:BB:CC:DD:EE:01", pool)
    acquired, evicted = await pool._evict_idle_peers(requester, [])
    assert acquired is True
    assert evicted is False
    assert requester in pool._connecting


async def test_acquire_slot_continues_after_eviction_until_slot_frees():
    pool = HelloFairyConnectionPool(max_connections=1)
    requester, _client_r, _writes_r = _verified_curtain("AA:BB:CC:DD:EE:01", pool)
    peer, peer_client, _writes_p = _verified_curtain("AA:BB:CC:DD:EE:02", pool)
    calls = []

    async def disconnect_fake():
        calls.append(True)
        if len(calls) > 1:
            peer_client.is_connected = False
        return True

    peer.disconnect_if_idle = AsyncMock(side_effect=disconnect_fake)
    with patch("custom_components.ha_hello_fairy_ble.api.asyncio.sleep", AsyncMock()):
        await pool.acquire_slot(requester)
    assert requester in pool._connecting
    assert peer_client.is_connected is False


async def test_connect_reraises_non_recoverable_error(api):
    api._ble_device = None
    with pytest.raises(ConnectionError, match="not been discovered"):
        await api._connect()


async def test_release_previous_connection_wraps_disconnect_failure(api):
    api._client = SimpleNamespace(
        is_connected=True,
        disconnect=AsyncMock(side_effect=BleakError("radio failed")),
    )
    with pytest.raises(ConnectionError, match="could not be released"):
        await api._release_previous_connection()


async def test_cleanup_failed_setup_reports_disconnect_failure(api):
    api._client = SimpleNamespace(
        is_connected=True,
        disconnect=AsyncMock(side_effect=BleakError("radio failed")),
    )
    failed = await api._cleanup_failed_setup("%s cleanup failed for %s")
    assert failed is True


async def test_connect_once_cancelled_during_subscribe_cleans_up(api):
    fake_client = SimpleNamespace(
        is_connected=True,
        start_notify=AsyncMock(side_effect=asyncio.CancelledError()),
        disconnect=AsyncMock(),
    )
    with patch("bleak_retry_connector.establish_connection", AsyncMock(return_value=fake_client)):
        with pytest.raises(asyncio.CancelledError):
            await api._connect_once()
    assert api._client is None
    fake_client.disconnect.assert_awaited_once()


async def test_in_step_refuses_a_single_curtain():
    api, _client, _writes = _verified_curtain("AA:BB:CC:DD:EE:01")
    with pytest.raises(InStepUploadUnavailable, match="one picture pair per curtain"):
        await set_two_picture_animations_in_step([api], IN_STEP_FRAMES[:1], IN_STEP_PLAYBACK)


async def test_in_step_refuses_when_native_offset_unavailable():
    pool = HelloFairyConnectionPool()
    a, _client_a, _writes_a = _verified_curtain("AA:BB:CC:DD:EE:01", pool)
    b, _client_b, _writes_b = _verified_curtain("AA:BB:CC:DD:EE:02", pool)
    with patch.object(HelloFairyAPI, "_native_offset", side_effect=ValueError("bad offset")):
        with pytest.raises(InStepUploadUnavailable, match="bad offset"):
            await set_two_picture_animations_in_step([a, b], IN_STEP_FRAMES, IN_STEP_PLAYBACK)


async def test_in_step_propagates_cancelled_preflight():
    a, _client_a, _writes_a = _verified_curtain("AA:BB:CC:DD:EE:01")
    b, _client_b, _writes_b = _verified_curtain("AA:BB:CC:DD:EE:02")
    b._prepare_diy_locked = AsyncMock(side_effect=asyncio.CancelledError())
    with pytest.raises(asyncio.CancelledError):
        await set_two_picture_animations_in_step([a, b], IN_STEP_FRAMES, IN_STEP_PLAYBACK)
