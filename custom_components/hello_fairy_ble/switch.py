"""Write-only curtain switches for the captured BSL78A profile.

Flip and remote state has no readback in the original captures. These entities
report only the last requested value and mark it as unconfirmed.
"""

from __future__ import annotations

from homeassistant.components.switch import SwitchEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import HelloFairyCoordinator


async def async_setup_entry(
    hass: HomeAssistant,
    config_entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up curtain switches when the captured profile is present."""
    coordinator: HelloFairyCoordinator = config_entry.runtime_data.coordinator
    async_add_entities(
        [
            HelloFairyCurtainSwitch(coordinator, "flip", "Image flip"),
            HelloFairyCurtainSwitch(coordinator, "remote", "Physical remote"),
        ],
        True,
    )


class HelloFairyCurtainSwitch(CoordinatorEntity[HelloFairyCoordinator], SwitchEntity):
    """A switch whose state is the last requested value, not a device report."""

    def __init__(self, coordinator: HelloFairyCoordinator, control: str, name: str) -> None:
        super().__init__(coordinator)
        self._control = control
        self._attr_translation_key = control
        self._attr_icon = "mdi:flip-horizontal" if control == "flip" else "mdi:remote"
        self._attr_name = name
        self._attr_unique_id = f"{coordinator.device_address}_{control}"
        self._attr_device_info = DeviceInfo(
            manufacturer="Hello Fairy",
            model=coordinator.device_name,
            serial_number=coordinator.device_address,
            identifiers={(DOMAIN, coordinator.device_address)},
        )

    @callback
    def _handle_coordinator_update(self) -> None:
        self.async_write_ha_state()

    @property
    def available(self) -> bool:
        return super().available and self.coordinator.curtain_profile_captured

    @property
    def is_on(self) -> bool | None:
        values = self.coordinator.curtain_controls
        return values.get(self._control)

    @property
    def extra_state_attributes(self) -> dict:
        return {
            "device_confirmed": False,
            "state_source": "last_requested_write",
        }

    async def _set(self, enabled: bool) -> None:
        if self._control == "flip":
            await self.coordinator.set_flip(enabled)
        else:
            await self.coordinator.set_remote(enabled)
        self.async_write_ha_state()

    async def async_turn_on(self, **kwargs) -> None:
        await self._set(True)

    async def async_turn_off(self, **kwargs) -> None:
        await self._set(False)
