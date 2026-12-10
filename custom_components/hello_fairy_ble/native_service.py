"""Validated native actions for Home Assistant automations and services.

Generated with aurora@aurora-smart-home (ha-integration-dev skill)
https://github.com/tonylofgren/aurora-smart-home
"""

import voluptuous as vol
from bleak import BleakError
from homeassistant.exceptions import HomeAssistantError

from .const import DOMAIN
from .native_validation import SCHEMAS


async def perform_native(hass, address, action, payload):
    """Validate before stopping playback or attempting a connection."""
    if action not in SCHEMAS:
        raise ValueError("Unsupported native action")
    values = SCHEMAS[action](payload)
    coordinator = next(
        (
            e.runtime_data.coordinator
            for e in hass.config_entries.async_entries(DOMAIN)
            if getattr(e, "runtime_data", None) is not None
            and e.runtime_data.coordinator.device_address.upper() == address.strip().upper()
        ),
        None,
    )
    if coordinator is None:
        raise ValueError("Curtain is not configured or loaded")
    if action == "inspect":
        await coordinator.inspect_native()
        return coordinator.studio_snapshot
    return await coordinator.set_native(action, values)


async def async_setup_native(hass):
    """Register the explicit native_control action once."""

    async def service(call):
        try:
            await perform_native(
                hass, call.data["address"], call.data["action"], call.data["payload"]
            )
        except (ValueError, vol.Invalid, OSError, RuntimeError, TimeoutError, BleakError) as err:
            raise HomeAssistantError(str(err)) from err

    hass.services.async_register(
        DOMAIN,
        "native_control",
        service,
        schema=vol.Schema(
            {
                vol.Required("address"): str,
                vol.Required("action"): vol.In(SCHEMAS),
                vol.Optional("payload", default=dict): dict,
            }
        ),
    )
