"""Mode and effect selects for virtual curtain groups."""

from __future__ import annotations

from homeassistant.components.select import SelectEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_NAME
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DOMAIN
from .group_state import ensure_group_state

GROUP_MODES = ("Picture", "Color", "Sound")
GROUP_EFFECTS = ("Still", "Up", "Down", "Left", "Right", "Blink", "Breathe")
EFFECT_TO_WIRE = {name: index for index, name in enumerate(GROUP_EFFECTS)}
WIRE_TO_EFFECT = {index: name for name, index in EFFECT_TO_WIRE.items()}


async def async_setup_entry(
    hass: HomeAssistant,
    config_entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up selects only for virtual group entries."""
    if config_entry.data.get("entry_type") != "group":
        return
    async_add_entities(
        [
            HelloFairyGroupSelect(hass, config_entry, "operating_mode", GROUP_MODES, "mdi:palette"),
            HelloFairyGroupSelect(hass, config_entry, "effect", GROUP_EFFECTS, "mdi:arrow-up-down"),
        ]
    )


class HelloFairyGroupSelect(SelectEntity):
    """Select entity backed by last-requested group state."""

    _attr_has_entity_name = True

    def __init__(
        self,
        hass: HomeAssistant,
        config_entry: ConfigEntry,
        control: str,
        options: tuple[str, ...],
        icon: str,
    ) -> None:
        self.hass = hass
        self._entry = config_entry
        self._control = control
        self._attr_translation_key = control
        self._attr_options = list(options)
        self._attr_icon = icon
        self._attr_unique_id = f"group_{config_entry.entry_id}_{control}"
        self._attr_device_info = {
            "identifiers": {(DOMAIN, config_entry.unique_id)},
            "name": config_entry.data.get(CONF_NAME, "Curtain group"),
            "manufacturer": "Hello Fairy",
            "model": "Virtual curtain group",
        }

    @property
    def current_option(self) -> str | None:
        state = ensure_group_state(self.hass, self._entry.entry_id)
        if self._control == "effect":
            return WIRE_TO_EFFECT.get(state["direction"])
        return state["mode"]

    async def async_select_option(self, option: str) -> None:
        if option not in self._attr_options:
            raise ValueError(f"Unsupported option: {option}")
        state = ensure_group_state(self.hass, self._entry.entry_id)
        if self._control == "effect":
            await self.hass.services.async_call(
                DOMAIN,
                "curtain_group_picture",
                {
                    "addresses": self._entry.data["members"],
                    "primary": state["primary"],
                    "variant": state["variant"],
                    "speed": state["speed"],
                    "direction": EFFECT_TO_WIRE[option],
                    "brightness": state["brightness"],
                },
                blocking=True,
            )
            state["direction"] = EFFECT_TO_WIRE[option]
        else:
            fields = (
                "primary",
                "variant",
                "speed",
                "direction",
                "brightness",
                "hue",
                "saturation",
                "value",
                "music_mode",
                "music_sensitivity",
                "auto_color",
            )
            data = {"addresses": self._entry.data["members"], "mode": option}
            data.update({key: state[key] for key in fields})
            await self.hass.services.async_call(DOMAIN, "curtain_group_mode", data, blocking=True)
            state["mode"] = option
        self.async_write_ha_state()
