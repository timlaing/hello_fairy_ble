"""Targeted tests for the module-level handlers extracted from async_setup.

The handlers were moved out of async_setup for Sonar S3776; these tests
exercise each service through the real HA service registry (plus the two
two-picture validation branches that the voluptuous schema shadows) so the
moved lines keep coverage.
"""

from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

import pytest
from homeassistant.exceptions import ServiceValidationError
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components import ha_hello_fairy_ble as integration
from custom_components.ha_hello_fairy_ble import RuntimeData, async_setup
from custom_components.ha_hello_fairy_ble.const import DOMAIN
from custom_components.ha_hello_fairy_ble.pixel_protocol import PIXEL_OFF, rgb_to_pixel_byte
from custom_components.ha_hello_fairy_ble.string_protocol import MAX_SAVED_PATTERNS

from .conftest import ADDRESS

SECOND = "AA:BB:CC:DD:EE:02"


def _coordinator(entry, address=ADDRESS):
    return SimpleNamespace(
        device_address=address,
        config_entry=entry,
        saved_patterns={},
        enter_draw_mode=AsyncMock(),
        clear_pixels=AsyncMock(),
        set_pixel=AsyncMock(),
        set_frame=AsyncMock(),
        set_two_picture_animation=AsyncMock(),
        set_diy_playback=AsyncMock(),
        sync_curtain_clock=AsyncMock(),
        set_builtin_picture=AsyncMock(),
        set_curtain_music=AsyncMock(),
        set_color_hsv=AsyncMock(),
        set_native=AsyncMock(),
        set_power=AsyncMock(),
        request_status=AsyncMock(),
        upload_static_frame=AsyncMock(),
        configure_native_group=AsyncMock(),
        release_native_group=AsyncMock(),
        set_string_pattern=AsyncMock(),
    )


def _add_device(hass, address=ADDRESS):
    entry = MockConfigEntry(
        domain=DOMAIN, title="Curtain", unique_id=address, data={"address": address}
    )
    entry.add_to_hass(hass)
    coordinator = _coordinator(entry, address)
    entry.runtime_data = RuntimeData(coordinator, Mock())
    return entry, coordinator


@pytest.mark.parametrize(
    "value,expected",
    [
        (0, 0),
        (180, 180),
        ([255, 0, 0], rgb_to_pixel_byte(255, 0, 0)),
        ((0, 255, 0), rgb_to_pixel_byte(0, 255, 0)),
        ("red", rgb_to_pixel_byte(255, 0, 0)),
        ("#00ff00", rgb_to_pixel_byte(0, 255, 0)),
        ("0000ff", rgb_to_pixel_byte(0, 0, 255)),
        (" WHITE ", 0xFF),
        ("off", PIXEL_OFF),
    ],
)
def test_normalize_color_accepts_supported_forms(value, expected):
    assert integration._normalize_color(value) == expected


@pytest.mark.parametrize(
    "value",
    [True, 181, [256, 0, 0], [255, 0], [1.5, 0, 0], "#zzzzzz", "chartreuse", None],
)
def test_normalize_color_rejects_unsupported_forms(value):
    with pytest.raises(ValueError):
        integration._normalize_color(value)


def test_normalize_frame_rejects_non_list():
    with pytest.raises(ValueError, match="must be a list"):
        integration._normalize_frame("nope", 400)


async def test_draw_clear_and_test_pattern_services(hass):
    _, coordinator = _add_device(hass)
    # A virtual-group entry ahead of the device must be skipped by address lookup.
    group = MockConfigEntry(
        domain=DOMAIN,
        unique_id="group-skip",
        data={"entry_type": "group", "members": [ADDRESS]},
    )
    group.add_to_hass(hass)
    group.runtime_data = RuntimeData(SimpleNamespace(device_address=ADDRESS), Mock())
    assert await async_setup(hass, {})

    await hass.services.async_call(DOMAIN, "enter_draw_mode", {"address": ADDRESS}, blocking=True)
    coordinator.enter_draw_mode.assert_awaited_once()

    await hass.services.async_call(DOMAIN, "clear_matrix", {"address": ADDRESS}, blocking=True)
    coordinator.clear_pixels.assert_awaited_once()

    await hass.services.async_call(DOMAIN, "test_pattern", {"address": ADDRESS}, blocking=True)
    frame = coordinator.set_frame.await_args.args[0]
    assert len(frame) == 400
    assert frame[0] == rgb_to_pixel_byte(255, 0, 0)
    assert frame[19] == rgb_to_pixel_byte(0, 255, 0)
    assert frame[380] == rgb_to_pixel_byte(0, 0, 255)
    assert frame[-1] == 0xFF
    assert frame[20] == 0xFF
    assert frame[21] == PIXEL_OFF


async def test_set_pixel_rgb_byte_and_errors(hass):
    _, coordinator = _add_device(hass)
    assert await async_setup(hass, {})

    await hass.services.async_call(
        DOMAIN,
        "set_pixel",
        {"address": ADDRESS, "x": 1, "y": 2, "rgb": [255, 0, 0]},
        blocking=True,
    )
    coordinator.set_pixel.assert_awaited_once_with(1, 2, rgb_to_pixel_byte(255, 0, 0))
    coordinator.set_pixel.reset_mock()

    await hass.services.async_call(
        DOMAIN,
        "set_pixel",
        {"address": ADDRESS, "x": 0, "y": 0, "color_byte": 254},
        blocking=True,
    )
    coordinator.set_pixel.assert_awaited_once_with(0, 0, 254)

    for payload in (
        {"address": ADDRESS, "x": 0, "y": 0, "rgb": [255, 0, 0], "color_byte": 254},
        {"address": ADDRESS, "x": 0, "y": 0},
    ):
        with pytest.raises(ServiceValidationError, match="exactly one"):
            await hass.services.async_call(DOMAIN, "set_pixel", payload, blocking=True)

    with pytest.raises(ServiceValidationError, match="RGB channels"):
        await hass.services.async_call(
            DOMAIN,
            "set_pixel",
            {"address": ADDRESS, "x": 0, "y": 0, "rgb": [999, 0, 0]},
            blocking=True,
        )


async def test_two_picture_and_diy_playback_services(hass):
    _, coordinator = _add_device(hass)
    assert await async_setup(hass, {})

    frames = [[0] * 400, [255] * 400]
    await hass.services.async_call(
        DOMAIN,
        "set_two_picture_animation",
        {"address": ADDRESS, "frames": frames, "experimental": True},
        blocking=True,
    )
    coordinator.set_two_picture_animation.assert_awaited_once_with(frames)

    await hass.services.async_call(
        DOMAIN,
        "set_diy_playback",
        {
            "address": ADDRESS,
            "kind": "picture",
            "movement": "still",
            "speed": 50,
            "brightness": 100,
        },
        blocking=True,
    )
    coordinator.set_diy_playback.assert_awaited_once_with("picture", "still", 50, 100)

    # The schema already enforces these, so call the handler directly.
    missing_flag = SimpleNamespace(data={"address": ADDRESS, "frames": frames})
    with pytest.raises(ServiceValidationError, match="experimental"):
        await integration._handle_two_picture_animation(hass, missing_flag)
    one_frame = SimpleNamespace(
        data={"address": ADDRESS, "frames": frames[:1], "experimental": True}
    )
    with pytest.raises(ServiceValidationError, match="exactly two"):
        await integration._handle_two_picture_animation(hass, one_frame)


async def test_curtain_clock_defaults_epoch_to_now(hass):
    _, coordinator = _add_device(hass)
    assert await async_setup(hass, {})

    await hass.services.async_call(
        DOMAIN, "curtain_sync_clock", {"address": ADDRESS}, blocking=True
    )
    awaited = coordinator.sync_curtain_clock.await_args
    assert isinstance(awaited.args[0], int)
    assert awaited.args[0] > 0
    assert awaited.kwargs == {"sign": 0, "offset_minutes": 0}


async def test_static_image_pixels_and_rgb(hass):
    _, coordinator = _add_device(hass)
    assert await async_setup(hass, {})

    await hass.services.async_call(
        DOMAIN, "static_image", {"address": ADDRESS, "pixels": [0] * 400}, blocking=True
    )
    frame = coordinator.upload_static_frame.await_args.args[0]
    assert len(frame) == 400
    assert frame[0] == 0
    coordinator.upload_static_frame.reset_mock()

    await hass.services.async_call(
        DOMAIN,
        "static_image",
        {"address": ADDRESS, "rgb": [[255, 0, 0]] * 400},
        blocking=True,
    )
    rgb_frame = coordinator.upload_static_frame.await_args.args[0]
    assert len(rgb_frame) == 400
    assert len(set(rgb_frame)) == 1


async def test_static_group_image_validation_branches(hass):
    _, first = _add_device(hass)
    _, second = _add_device(hass, SECOND)
    assert await async_setup(hass, {})

    with pytest.raises(ServiceValidationError, match="distinct"):
        await hass.services.async_call(
            DOMAIN,
            "static_group_image",
            {"addresses": [ADDRESS, ADDRESS], "pixels": [0] * 800},
            blocking=True,
        )
    with pytest.raises(ServiceValidationError, match="exactly two"):
        await hass.services.async_call(
            DOMAIN,
            "static_group_image",
            {"addresses": [ADDRESS], "pixels": [0] * 800},
            blocking=True,
        )
    with pytest.raises(ServiceValidationError, match="orientations must match"):
        await hass.services.async_call(
            DOMAIN,
            "static_group_image",
            {"addresses": [ADDRESS, SECOND], "pixels": [0] * 800, "orientations": [{}]},
            blocking=True,
        )
    first.upload_static_frame.assert_not_awaited()
    second.upload_static_frame.assert_not_awaited()


async def test_group_mode_all_modes_and_partial_failure(hass):
    _, coordinator = _add_device(hass)
    assert await async_setup(hass, {})

    await hass.services.async_call(
        DOMAIN,
        "curtain_group_mode",
        {"addresses": [ADDRESS], "mode": "Color"},
        blocking=True,
    )
    coordinator.set_color_hsv.assert_awaited_once_with(0, 0, 100)

    await hass.services.async_call(
        DOMAIN,
        "curtain_group_mode",
        {"addresses": [ADDRESS], "mode": "Picture"},
        blocking=True,
    )
    coordinator.set_builtin_picture.assert_awaited_once_with(1, 1, 100, 4, 100)

    await hass.services.async_call(
        DOMAIN,
        "curtain_group_mode",
        {"addresses": [ADDRESS], "mode": "Sound"},
        blocking=True,
    )
    coordinator.set_curtain_music.assert_awaited_once_with(4, 50, 100, 0, 0, True)

    coordinator.set_color_hsv = AsyncMock(side_effect=RuntimeError("device refused"))
    with pytest.raises(ServiceValidationError, match="partially applied"):
        await hass.services.async_call(
            DOMAIN,
            "curtain_group_mode",
            {"addresses": [ADDRESS], "mode": "Color"},
            blocking=True,
        )


async def test_group_timer_power_picture_and_release_branches(hass):
    _, coordinator = _add_device(hass)
    assert await async_setup(hass, {})

    await hass.services.async_call(
        DOMAIN,
        "curtain_group_timer",
        {"addresses": [ADDRESS], "seconds": 60},
        blocking=True,
    )
    coordinator.set_native.assert_awaited_once_with("countdown", {"seconds": 60, "power": True})

    coordinator.set_native = AsyncMock(side_effect=RuntimeError("no response"))
    with pytest.raises(ServiceValidationError, match="partially applied"):
        await hass.services.async_call(
            DOMAIN,
            "curtain_group_timer",
            {"addresses": [ADDRESS], "seconds": 60},
            blocking=True,
        )

    coordinator.set_power = AsyncMock()
    coordinator.request_status = AsyncMock()
    await hass.services.async_call(
        DOMAIN, "curtain_group_power", {"addresses": [ADDRESS], "state": True}, blocking=True
    )
    coordinator.set_power.assert_awaited_once_with(True, force=True)
    coordinator.request_status.assert_awaited_once()

    # A failed status refresh after power-on is logged, not fatal to the group.
    coordinator.set_power = AsyncMock()
    coordinator.request_status = AsyncMock(side_effect=TimeoutError("late status"))
    await hass.services.async_call(
        DOMAIN, "curtain_group_power", {"addresses": [ADDRESS], "state": True}, blocking=True
    )
    coordinator.set_power.assert_awaited_once_with(True, force=True)

    coordinator.set_power = AsyncMock(side_effect=RuntimeError("down"))
    with pytest.raises(ServiceValidationError, match="partially applied"):
        await hass.services.async_call(
            DOMAIN, "curtain_group_power", {"addresses": [ADDRESS], "state": True}, blocking=True
        )

    coordinator.set_builtin_picture = AsyncMock()
    picture = {
        "addresses": [ADDRESS],
        "primary": 1,
        "variant": 2,
        "speed": 3,
        "direction": 4,
        "brightness": 5,
    }
    await hass.services.async_call(DOMAIN, "curtain_group_picture", picture, blocking=True)
    coordinator.set_builtin_picture.assert_awaited_once_with(1, 2, 3, 4, 5)

    coordinator.set_builtin_picture = AsyncMock(side_effect=RuntimeError("down"))
    with pytest.raises(ServiceValidationError, match="partially applied"):
        await hass.services.async_call(DOMAIN, "curtain_group_picture", picture, blocking=True)

    coordinator.release_native_group = AsyncMock(side_effect=RuntimeError("stuck"))
    with pytest.raises(ServiceValidationError, match="partially released"):
        await hass.services.async_call(
            DOMAIN, "curtain_release_group", {"addresses": [ADDRESS]}, blocking=True
        )


async def test_set_string_pattern_rejected_branches(hass):
    _, coordinator = _add_device(hass)
    assert await async_setup(hass, {})

    with pytest.raises(ServiceValidationError, match="save_as needs colors"):
        await hass.services.async_call(
            DOMAIN,
            "set_string_pattern",
            {"address": ADDRESS, "pattern": "Deck", "save_as": "New"},
            blocking=True,
        )

    with pytest.raises(ServiceValidationError, match="Give either"):
        await hass.services.async_call(
            DOMAIN, "set_string_pattern", {"address": ADDRESS}, blocking=True
        )

    coordinator.saved_patterns = {
        f"P{index}": {"colors": "red"} for index in range(MAX_SAVED_PATTERNS)
    }
    with pytest.raises(ServiceValidationError, match="patterns can be saved"):
        await hass.services.async_call(
            DOMAIN,
            "set_string_pattern",
            {"address": ADDRESS, "colors": "red", "save_as": "Overflow"},
            blocking=True,
        )
    coordinator.set_string_pattern.assert_not_awaited()
