"""Explicit device buttons for Hello Fairy controllers.

Generated with aurora@aurora-smart-home (ha-integration-dev skill)
https://github.com/tonylofgren/aurora-smart-home
"""

from __future__ import annotations

from bleak import BleakError
from homeassistant.components.button import ButtonEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import HelloFairyCoordinator
from .group_state import group_parent


class HelloFairyRefreshStatusButton(CoordinatorEntity[HelloFairyCoordinator], ButtonEntity):
    """Explicitly request the current device status (AA 01 00 AB)."""

    _attr_has_entity_name = True
    _attr_translation_key = "refresh_status"
    _attr_icon = "mdi:refresh"
    _attr_entity_category = EntityCategory.DIAGNOSTIC

    def __init__(self, coordinator: HelloFairyCoordinator) -> None:
        """Initialise the refresh-status button."""
        super().__init__(coordinator)
        self._attr_unique_id = f"{coordinator.device_address}_refresh_status"
        via = group_parent(getattr(coordinator, "hass", None), coordinator.device_address)
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, coordinator.device_address)},
            **({"via_device_id": via} if via else {}),
        )

    @property
    def available(self) -> bool:
        """Return True if the BLE device has been discovered."""
        return super().available and self.coordinator.device_discovered

    async def async_press(self) -> None:
        """Request fresh device state from the controller."""
        try:
            await self.coordinator.request_status()
        except (ConnectionError, TimeoutError, RuntimeError, BleakError) as err:
            raise HomeAssistantError(str(err)) from err


async def async_setup_entry(  # NOSONAR - HA platform contract requires async
    _hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up device buttons."""
    if entry.data.get("entry_type") == "group":
        return
    runtime = getattr(entry, "runtime_data", None)
    coordinator = getattr(runtime, "coordinator", None)
    if coordinator is not None:
        async_add_entities([HelloFairyRefreshStatusButton(coordinator)])
