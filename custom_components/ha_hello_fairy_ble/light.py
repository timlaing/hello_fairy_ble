"""Hello Fairy Light platform."""

from __future__ import annotations

import asyncio
import logging

from bleak import BleakError
from homeassistant.components.light import (
    ATTR_BRIGHTNESS,
    ATTR_EFFECT,
    ATTR_HS_COLOR,
    ATTR_RGB_COLOR,
    ColorMode,
    LightEntity,
    LightEntityFeature,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_NAME
from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN, EFFECT_PRESETS
from .coordinator import HelloFairyCoordinator
from .group_state import ensure_group_state, group_parent

_LOGGER = logging.getLogger(__name__)


def brightness_scale(
    brightness_pct: int, from_min: int, from_max: int, to_min: int, to_max: int
) -> int:
    """Scale brightness between different ranges."""
    return int(to_min + (brightness_pct - from_min) * (to_max - to_min) / (from_max - from_min))


async def async_setup_entry(
    hass: HomeAssistant,
    config_entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
):
    """Set up Hello Fairy Light."""
    if config_entry.data.get("entry_type") == "group":
        async_add_entities([HelloFairyGroupLight(hass, config_entry)], True)
        return
    coordinator: HelloFairyCoordinator = config_entry.runtime_data.coordinator
    async_add_entities([HelloFairyLight(coordinator)], True)


class HelloFairyLight(CoordinatorEntity[HelloFairyCoordinator], LightEntity):
    """Hello Fairy Bluetooth Light Entity."""

    _attr_supported_color_modes = {ColorMode.HS}
    _attr_color_mode = ColorMode.HS
    _attr_supported_features = LightEntityFeature.EFFECT

    def __init__(self, coordinator: HelloFairyCoordinator) -> None:
        """Initialize Hello Fairy light entity."""
        super().__init__(coordinator)
        self._attr_name = coordinator.device_name
        self._attr_unique_id = coordinator.device_address
        via = group_parent(getattr(coordinator, "hass", None), coordinator.device_address)
        self._attr_device_info = DeviceInfo(
            manufacturer="Hello Fairy",
            model=coordinator.device_name,
            serial_number=coordinator.device_address,
            identifiers={(DOMAIN, coordinator.device_address)},
            **({"via_device_id": via} if via else {}),
        )

    @callback
    def _handle_coordinator_update(self) -> None:
        self.async_write_ha_state()

    @property
    def available(self) -> bool:
        """Return True if the BLE device has been discovered."""
        return super().available and self.coordinator.device_discovered

    @property
    def brightness(self) -> int | None:
        """Return the current brightness (0-255)."""
        if self.coordinator.data.brightness is not None:
            # Convert from Hello Fairy range (0-100) to HA range (0-255)
            return brightness_scale(self.coordinator.data.brightness, 0, 100, 0, 255)
        return None

    @property
    def is_on(self) -> bool | None:
        """Return true if light is on."""
        return self.coordinator.data.state

    @property
    def hs_color(self) -> tuple[float, float]:
        """HS colour picker; uses music colour while in Sound mode."""
        state = ensure_group_state(self.hass, self.coordinator.config_entry.entry_id)
        if state["mode"] == "Sound":
            return (float(state["music_hue"]), float(state["music_saturation"]))
        return (float(state["hue"]), float(state["saturation"]))

    @property
    def effect_list(self) -> list[str] | None:
        """Return list of available effects."""
        return self.coordinator.data.available_effects

    @property
    def effect(self) -> str | None:
        """Return current effect."""
        if self.coordinator.data.mode != 2:
            return None
        if getattr(self.coordinator.data, "current_pattern", None):
            return self.coordinator.data.current_pattern
        if self.coordinator.data.current_preset:
            # Find effect name by preset number
            preset_num = self.coordinator.data.current_preset
            for effect_name, preset_value in EFFECT_PRESETS.items():
                if preset_value == preset_num:
                    return effect_name
        return None

    async def async_turn_on(self, **kwargs):
        """Turn device on."""
        brightness_100 = (
            brightness_scale(kwargs.get(ATTR_BRIGHTNESS, 255), 0, 255, 0, 100)
            if ATTR_BRIGHTNESS in kwargs
            else None
        )

        if ATTR_EFFECT in kwargs:
            saved = getattr(self.coordinator, "saved_patterns", {})
            await self._apply_effect(kwargs[ATTR_EFFECT], brightness_100, saved)
        elif ATTR_HS_COLOR in kwargs:
            await self._apply_hs_color(kwargs[ATTR_HS_COLOR], brightness_100)
        elif ATTR_RGB_COLOR in kwargs:
            await self._apply_rgb_color(kwargs[ATTR_RGB_COLOR], brightness_100)
        elif brightness_100 is not None:
            await self._apply_brightness_only(brightness_100)
        else:
            await self.coordinator.set_power(True)

        # Update state
        await self.coordinator.async_request_refresh()

    async def _apply_effect(self, effect_name, brightness_100, saved):
        """Apply a saved pattern or a built-in/unknown effect."""
        if effect_name in saved:
            try:
                await self.coordinator.apply_saved_pattern(effect_name, brightness=brightness_100)
            except ValueError as err:
                raise ServiceValidationError(str(err)) from err
            except (ConnectionError, TimeoutError, RuntimeError, BleakError) as err:
                raise HomeAssistantError(str(err)) from err
            return
        if effect_name not in EFFECT_PRESETS:
            await self.coordinator.set_power(True)
        await self.coordinator.set_effect(effect_name, brightness=brightness_100)

    def _hs_target_brightness(self, brightness_100, state):
        """Brightness for a colour-only HS request."""
        if brightness_100 is not None:
            return brightness_100
        data = getattr(self.coordinator, "data", None)
        current = data.brightness if data is not None else None
        if current is not None:
            return current
        return state["value"]

    async def _apply_hs_color(self, hs_color, brightness_100):
        """Apply an HS colour request in Sound or Color mode."""
        hue, saturation = hs_color
        hue, saturation = int(hue), int(saturation)
        state = ensure_group_state(self.hass, self.coordinator.config_entry.entry_id)
        if state["mode"] == "Sound":
            await self.coordinator.set_curtain_music(
                state["music_style"],
                state["music_sensitivity"],
                state["music_brightness"],
                hue,
                saturation,
                False,  # manual colour disables automatic colour
            )
            state.update(music_hue=hue, music_saturation=saturation, auto_color=False)
            return
        # Keep the device's current brightness when the request only
        # changes colour; an explicit zero must not fall back.
        target = self._hs_target_brightness(brightness_100, state)
        await self.coordinator.set_color_hsv(hue, saturation, target)
        state.update(hue=hue, saturation=saturation)

    async def _apply_rgb_color(self, rgb_color, brightness_100):
        """Apply an RGB colour request, preserving brightness if unspecified."""
        red, green, blue = rgb_color
        data = getattr(self.coordinator, "data", None)
        current_brightness = data.brightness if data is not None else None
        target_brightness = brightness_100 if brightness_100 is not None else current_brightness
        await self.coordinator.set_color_rgb(red, green, blue, brightness=target_brightness)

    async def _apply_brightness_only(self, brightness_100):
        """Apply a brightness-only request, waiting after power-on if needed."""
        data = getattr(self.coordinator, "data", None)
        was_on = bool(data is not None and data.state)
        await self.coordinator.set_power(True)
        if not was_on:
            await asyncio.sleep(0.1)
        await self.coordinator.set_brightness(brightness_100)

    async def async_turn_off(self, **kwargs):
        """Turn device off."""
        await self.coordinator.set_power(False)
        await self.coordinator.async_request_refresh()


class HelloFairyGroupLight(LightEntity):
    """Light entity for a virtual group combining several curtains."""

    _attr_supported_color_modes = {ColorMode.HS}
    _attr_color_mode = ColorMode.HS
    _attr_icon = "mdi:lightbulb"

    def __init__(self, hass: HomeAssistant, config_entry: ConfigEntry) -> None:
        self.hass = hass
        self._entry = config_entry
        self._attr_name = config_entry.data.get(CONF_NAME, "Curtain group")
        self._attr_unique_id = f"group_{config_entry.entry_id}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, config_entry.unique_id)},
            name=self._attr_name,
            manufacturer="Hello Fairy",
            model="Virtual curtain group",
        )

    @property
    def is_on(self) -> bool | None:
        from homeassistant.helpers import entity_registry as er

        registry = er.async_get(self.hass)
        states = [
            self.hass.states.get(entity_id)
            for entity_id in (
                registry.async_get_entity_id("light", DOMAIN, address)
                for address in self._entry.data["members"]
            )
            if entity_id
        ]
        reported = [state.state for state in states if state is not None]
        if "on" in reported:
            return True
        if reported and all(state == "off" for state in reported):
            return False
        # No usable device report: fall back to the last requested value.
        return ensure_group_state(self.hass, self._entry.entry_id)["power"]

    @property
    def hs_color(self) -> tuple[float, float]:
        state = ensure_group_state(self.hass, self._entry.entry_id)
        if state["mode"] == "Sound":
            return (float(state["music_hue"]), float(state["music_saturation"]))
        return (float(state["hue"]), float(state["saturation"]))

    @property
    def brightness(self) -> int | None:
        """Return the current brightness (0-255) for the active mode."""
        state = ensure_group_state(self.hass, self._entry.entry_id)
        if state["mode"] == "Sound":
            level = state["music_brightness"]
        elif state["mode"] == "Color":
            level = state["value"]
        else:
            level = state["brightness"]
        return brightness_scale(level, 0, 100, 0, 255)

    async def async_turn_on(self, **kwargs) -> None:
        request_brightness = (
            brightness_scale(kwargs[ATTR_BRIGHTNESS], 0, 255, 0, 100)
            if ATTR_BRIGHTNESS in kwargs
            else None
        )
        if ATTR_HS_COLOR in kwargs:
            hue, saturation = (int(v) for v in kwargs[ATTR_HS_COLOR])
            state = ensure_group_state(self.hass, self._entry.entry_id)
            if state["mode"] == "Sound":
                await self.hass.services.async_call(
                    DOMAIN,
                    "curtain_group_mode",
                    {
                        "addresses": self._entry.data["members"],
                        "mode": "Sound",
                        "music_mode": state["music_style"],
                        "music_sensitivity": state["music_sensitivity"],
                        "brightness": state["music_brightness"],
                        "hue": hue,
                        "saturation": saturation,
                        "auto_color": False,
                    },
                    blocking=True,
                )
                state.update(music_hue=hue, music_saturation=saturation, auto_color=False)
            else:
                value = request_brightness if request_brightness is not None else state["value"]
                await self.hass.services.async_call(
                    DOMAIN,
                    "curtain_group_mode",
                    {
                        "addresses": self._entry.data["members"],
                        "mode": "Color",
                        "hue": hue,
                        "saturation": saturation,
                        "value": value,
                    },
                    blocking=True,
                )
                state.update(hue=hue, saturation=saturation, mode="Color", value=value)
            self.async_write_ha_state()
            return
        if request_brightness is not None:
            state = ensure_group_state(self.hass, self._entry.entry_id)
            if state["mode"] == "Sound":
                await self.hass.services.async_call(
                    DOMAIN,
                    "curtain_group_mode",
                    {
                        "addresses": self._entry.data["members"],
                        "mode": "Sound",
                        "music_mode": state["music_style"],
                        "music_sensitivity": state["music_sensitivity"],
                        "brightness": request_brightness,
                        "hue": state["music_hue"],
                        "saturation": state["music_saturation"],
                        "auto_color": state["auto_color"],
                    },
                    blocking=True,
                )
                state["music_brightness"] = request_brightness
            elif state["mode"] == "Color":
                await self.hass.services.async_call(
                    DOMAIN,
                    "curtain_group_mode",
                    {
                        "addresses": self._entry.data["members"],
                        "mode": "Color",
                        "hue": state["hue"],
                        "saturation": state["saturation"],
                        "value": request_brightness,
                    },
                    blocking=True,
                )
                state["value"] = request_brightness
            else:
                await self.hass.services.async_call(
                    DOMAIN,
                    "curtain_group_picture",
                    {
                        "addresses": self._entry.data["members"],
                        "primary": state["primary"],
                        "variant": state["variant"],
                        "speed": state["speed"],
                        "direction": state["direction"],
                        "brightness": request_brightness,
                    },
                    blocking=True,
                )
                state["brightness"] = request_brightness
            self.async_write_ha_state()
            return
        await self._set_power(True)

    async def async_turn_off(self, **kwargs) -> None:
        await self._set_power(False)

    async def _set_power(self, state: bool) -> None:
        await self.hass.services.async_call(
            DOMAIN,
            "curtain_group_power",
            {"addresses": self._entry.data["members"], "state": state},
            blocking=True,
        )
        ensure_group_state(self.hass, self._entry.entry_id)["power"] = state
        self.async_write_ha_state()
