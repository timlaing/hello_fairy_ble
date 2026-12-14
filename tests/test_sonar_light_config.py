"""Coverage for the extracted light turn_on and pattern-validation helpers."""

from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.ha_hello_fairy_ble.const import CONF_PATTERNS, DOMAIN
from custom_components.ha_hello_fairy_ble.coordinator import HelloFairyApiData
from custom_components.ha_hello_fairy_ble.group_state import ensure_group_state
from custom_components.ha_hello_fairy_ble.light import HelloFairyLight

from .conftest import ADDRESS

ENTRY_ID = "sonar-light-entry"


def _make_coordinator(hass, *, state=True, brightness=30, saved_patterns=None):
    return SimpleNamespace(
        hass=hass,
        config_entry=SimpleNamespace(entry_id=ENTRY_ID),
        device_address=ADDRESS,
        device_name="Test Light",
        device_discovered=True,
        last_update_success=True,
        data=HelloFairyApiData(state=state, brightness=brightness),
        saved_patterns=saved_patterns or {},
        apply_saved_pattern=AsyncMock(),
        set_power=AsyncMock(),
        set_brightness=AsyncMock(),
        set_color_hsv=AsyncMock(),
        set_color_rgb=AsyncMock(),
        set_curtain_music=AsyncMock(),
        set_effect=AsyncMock(),
        async_request_refresh=AsyncMock(),
    )


def _make_light(hass, coordinator):
    light = HelloFairyLight(coordinator)
    light.hass = hass
    return light


async def test_turn_on_hs_color_explicit_brightness(hass):
    coordinator = _make_coordinator(hass, brightness=30)
    state = ensure_group_state(hass, ENTRY_ID)
    state.update(mode="Color", value=77)
    light = _make_light(hass, coordinator)

    await light.async_turn_on(hs_color=(120.6, 50.2), brightness=128)

    coordinator.set_color_hsv.assert_awaited_once_with(120, 50, 50)
    assert state["hue"] == 120
    assert state["saturation"] == 50
    coordinator.async_request_refresh.assert_awaited_once()


async def test_turn_on_hs_color_preserves_current_brightness(hass):
    coordinator = _make_coordinator(hass, brightness=30)
    state = ensure_group_state(hass, ENTRY_ID)
    state.update(mode="Color", value=77)
    light = _make_light(hass, coordinator)

    await light.async_turn_on(hs_color=(10, 20))

    coordinator.set_color_hsv.assert_awaited_once_with(10, 20, 30)


async def test_turn_on_hs_color_zero_brightness_does_not_fall_back(hass):
    coordinator = _make_coordinator(hass, brightness=30)
    state = ensure_group_state(hass, ENTRY_ID)
    state.update(mode="Color", value=77)
    light = _make_light(hass, coordinator)

    await light.async_turn_on(hs_color=(10, 20), brightness=0)

    coordinator.set_color_hsv.assert_awaited_once_with(10, 20, 0)


async def test_turn_on_hs_color_falls_back_to_group_value(hass):
    coordinator = _make_coordinator(hass, brightness=None)
    state = ensure_group_state(hass, ENTRY_ID)
    state.update(mode="Color", value=77)
    light = _make_light(hass, coordinator)

    await light.async_turn_on(hs_color=(10, 20))

    coordinator.set_color_hsv.assert_awaited_once_with(10, 20, 77)


async def test_turn_on_hs_color_without_data_falls_back_to_group_value(hass):
    coordinator = _make_coordinator(hass, brightness=30)
    coordinator.data = None
    state = ensure_group_state(hass, ENTRY_ID)
    state.update(mode="Color", value=66)
    light = _make_light(hass, coordinator)

    await light.async_turn_on(hs_color=(10, 20))

    coordinator.set_color_hsv.assert_awaited_once_with(10, 20, 66)


async def test_turn_on_hs_color_in_sound_mode(hass):
    coordinator = _make_coordinator(hass)
    state = ensure_group_state(hass, ENTRY_ID)
    state.update(
        mode="Sound",
        music_style=2,
        music_sensitivity=33,
        music_brightness=44,
        auto_color=True,
    )
    light = _make_light(hass, coordinator)

    await light.async_turn_on(hs_color=(200, 80))

    coordinator.set_curtain_music.assert_awaited_once_with(2, 33, 44, 200, 80, False)
    assert state["music_hue"] == 200
    assert state["music_saturation"] == 80
    assert state["auto_color"] is False


async def test_turn_on_without_attributes_only_powers_on(hass):
    coordinator = _make_coordinator(hass)
    light = _make_light(hass, coordinator)

    await light.async_turn_on()

    coordinator.set_power.assert_awaited_once_with(True)
    coordinator.async_request_refresh.assert_awaited_once()


async def test_turn_on_unknown_effect_powers_on_first(hass):
    coordinator = _make_coordinator(hass)
    light = _make_light(hass, coordinator)

    await light.async_turn_on(effect="UnknownEffect")

    coordinator.set_power.assert_awaited_once_with(True)
    coordinator.set_effect.assert_awaited_once_with("UnknownEffect", brightness=None)


async def test_turn_on_saved_pattern_value_error_is_validation_error(hass):
    coordinator = _make_coordinator(hass, saved_patterns={"Deck": {"colors": "red"}})
    coordinator.apply_saved_pattern.side_effect = ValueError("bad pattern")
    light = _make_light(hass, coordinator)

    with pytest.raises(ServiceValidationError, match="bad pattern"):
        await light.async_turn_on(effect="Deck")

    coordinator.async_request_refresh.assert_not_awaited()


async def test_turn_on_saved_pattern_connection_error_is_ha_error(hass):
    coordinator = _make_coordinator(hass, saved_patterns={"Deck": {"colors": "red"}})
    coordinator.apply_saved_pattern.side_effect = ConnectionError("gone")
    light = _make_light(hass, coordinator)

    with pytest.raises(HomeAssistantError, match="gone"):
        await light.async_turn_on(effect="Deck")

    coordinator.async_request_refresh.assert_not_awaited()


async def test_turn_on_rgb_without_data(hass):
    coordinator = _make_coordinator(hass)
    coordinator.data = None
    light = _make_light(hass, coordinator)

    await light.async_turn_on(rgb_color=(1, 2, 3))

    coordinator.set_color_rgb.assert_awaited_once_with(1, 2, 3, brightness=None)


async def test_turn_on_brightness_only_when_already_on(hass):
    coordinator = _make_coordinator(hass, state=True, brightness=10)
    light = _make_light(hass, coordinator)

    await light.async_turn_on(brightness=255)

    coordinator.set_power.assert_awaited_once_with(True)
    coordinator.set_brightness.assert_awaited_once_with(100)


PATTERN_INPUT = {
    "name": "Deck",
    "colors": "red*5, white*5",
    "fill": "repeat",
    "motion": "forward",
    "speed": 40,
    "brightness": 90,
}


async def _open_add_pattern(hass, entry):
    result = await hass.config_entries.options.async_init(entry.entry_id)
    assert result["type"] is FlowResultType.MENU
    return await hass.config_entries.options.async_configure(
        result["flow_id"], {"next_step_id": "add_pattern"}
    )


async def test_pattern_name_required(hass):
    entry = MockConfigEntry(domain=DOMAIN, data={"address": ADDRESS, "name": "Deck"})
    entry.add_to_hass(hass)

    result = await _open_add_pattern(hass, entry)
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {**PATTERN_INPUT, "name": "   "}
    )

    assert result["errors"] == {"name": "name_required"}


async def test_pattern_name_exists(hass):
    entry = MockConfigEntry(domain=DOMAIN, data={"address": ADDRESS, "name": "Deck"})
    entry.add_to_hass(hass)

    result = await _open_add_pattern(hass, entry)
    result = await hass.config_entries.options.async_configure(result["flow_id"], PATTERN_INPUT)
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert "Deck" in entry.options[CONF_PATTERNS]

    result = await _open_add_pattern(hass, entry)
    result = await hass.config_entries.options.async_configure(result["flow_id"], PATTERN_INPUT)

    assert result["errors"] == {"name": "name_exists"}
