"""Shared last-requested state for virtual group devices."""

from __future__ import annotations

from homeassistant.core import HomeAssistant

from .const import DOMAIN

GROUP_STATE_KEY = f"{DOMAIN}_group_state"


def ensure_group_state(hass: HomeAssistant, entry_id: str) -> dict:
    """Return the mutable last-requested state for one virtual group."""
    states = hass.data.setdefault(GROUP_STATE_KEY, {})
    return states.setdefault(
        entry_id,
        {
            "power": False,
            "primary": 1,
            "variant": 1,
            "speed": 100,
            "direction": 4,
            "brightness": 100,
            "mode": "Picture",
            "hue": 0,
            "saturation": 0,
            "value": 100,
            "auto_color": True,
            "music_style": 4,
            "music_sensitivity": 50,
            "music_brightness": 100,
            "music_hue": 0,
            "music_saturation": 100,
            "confirmed": False,
        },
    )
