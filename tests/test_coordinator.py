"""Coordinator lifecycle: the one-shot background initial status read (issue #22)."""

import asyncio
import logging
from unittest.mock import AsyncMock, Mock, patch

from bleak.backends.device import BLEDevice
from homeassistant.config_entries import ConfigEntryState
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.ha_hello_fairy_ble.const import DOMAIN
from custom_components.ha_hello_fairy_ble.coordinator import HelloFairyCoordinator

from .conftest import ADDRESS

CURTAIN_CAPABILITIES = {
    "firmware": "4.5.1",
    "model": "BSL78A",
    "led_count": 400,
    "columns": 20,
    "rows": 20,
    "diy_type": 3,
}


def _entry(hass):
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="Test curtain",
        unique_id=ADDRESS,
        state=ConfigEntryState.SETUP_IN_PROGRESS,
        data={"address": ADDRESS, "name": "Test curtain"},
    )
    entry.add_to_hass(hass)
    return entry


def _coordinator(hass, entry):
    with (
        patch(
            "custom_components.ha_hello_fairy_ble.coordinator.bluetooth.async_ble_device_from_address",
            return_value=None,
        ),
        patch(
            "custom_components.ha_hello_fairy_ble.coordinator.bluetooth.async_register_callback",
            return_value=Mock(),
        ),
    ):
        coordinator = HelloFairyCoordinator(hass, entry)
    # Simulate the device having been discovered without any radio I/O.
    coordinator._api.set_ble_device(BLEDevice(ADDRESS, "Test curtain", {}))
    return coordinator


async def test_initial_status_read_starts_once_per_discovery(hass):
    coordinator = _coordinator(hass, _entry(hass))
    coordinator._api.request_status = AsyncMock(return_value={"power": True})

    await coordinator._async_update_data()
    task = coordinator._initial_status_task
    assert task is not None

    # A later refresh must not start a second read.
    await coordinator._async_update_data()
    assert coordinator._initial_status_task is task

    await task
    coordinator._api.request_status.assert_awaited_once()
    await coordinator.async_shutdown()


async def test_initial_status_read_waits_for_device_discovery(hass):
    coordinator = _coordinator(hass, _entry(hass))
    coordinator._api.set_ble_device(None)
    coordinator._api.request_status = AsyncMock(return_value={})

    await coordinator._async_update_data()
    assert coordinator._initial_status_task is None
    coordinator._api.request_status.assert_not_awaited()

    coordinator._api.set_ble_device(BLEDevice(ADDRESS, "Test curtain", {}))
    await coordinator._async_update_data()
    assert coordinator._initial_status_task is not None
    await coordinator._initial_status_task
    coordinator._api.request_status.assert_awaited_once()
    await coordinator.async_shutdown()


async def test_initial_status_read_failure_logs_warning_and_keeps_refresh_usable(hass, caplog):
    coordinator = _coordinator(hass, _entry(hass))
    coordinator._api.request_status = AsyncMock(side_effect=TimeoutError("no answer"))

    with caplog.at_level(logging.WARNING):
        await coordinator._async_update_data()
        await coordinator._initial_status_task

    assert "Initial status read for Test curtain failed: no answer" in caplog.text
    # The Refresh status button stays available because the device is still discovered.
    assert coordinator.device_discovered
    await coordinator.async_shutdown()


async def test_initial_status_read_cancelled_on_shutdown(hass):
    coordinator = _coordinator(hass, _entry(hass))
    started = asyncio.Event()
    blocked = asyncio.Event()

    async def slow_status():
        started.set()
        await blocked.wait()

    coordinator._api.request_status = slow_status
    await coordinator._async_update_data()
    task = coordinator._initial_status_task
    assert task is not None
    await started.wait()

    await coordinator.async_shutdown()
    assert task.cancelled()


async def test_request_status_skips_flip_remote_on_non_captured_profile(hass):
    coordinator = _coordinator(hass, _entry(hass))
    coordinator._api.request_status = AsyncMock(return_value={"power": True})
    coordinator._api.query_flip = AsyncMock(return_value=True)
    coordinator._api.query_remote = AsyncMock(return_value=False)
    coordinator._async_push_data = Mock()

    assert not coordinator.curtain_profile_captured
    assert await coordinator.request_status() == {"power": True}

    coordinator._api.query_flip.assert_not_awaited()
    coordinator._api.query_remote.assert_not_awaited()
    coordinator._async_push_data.assert_called_once()
    await coordinator.async_shutdown()


async def test_request_status_reads_flip_remote_on_captured_profile(hass):
    coordinator = _coordinator(hass, _entry(hass))
    coordinator._api._device_info = dict(CURTAIN_CAPABILITIES)
    coordinator._api.request_status = AsyncMock(return_value={"power": True})
    coordinator._api.query_flip = AsyncMock(return_value=True)
    coordinator._api.query_remote = AsyncMock(return_value=False)
    coordinator._async_push_data = Mock()

    assert coordinator.curtain_profile_captured
    assert await coordinator.request_status() == {"power": True}

    coordinator._api.query_flip.assert_awaited_once()
    coordinator._api.query_remote.assert_awaited_once()
    await coordinator.async_shutdown()


async def test_request_status_keeps_report_when_optional_query_fails(hass):
    coordinator = _coordinator(hass, _entry(hass))
    coordinator._api._device_info = dict(CURTAIN_CAPABILITIES)
    coordinator._api.request_status = AsyncMock(return_value={"power": True})
    coordinator._api.query_flip = AsyncMock(side_effect=ValueError("wrong profile"))
    coordinator._api.query_remote = AsyncMock(side_effect=TimeoutError("no answer"))
    coordinator._async_push_data = Mock()

    assert await coordinator.request_status() == {"power": True}

    coordinator._api.query_flip.assert_awaited_once()
    coordinator._api.query_remote.assert_awaited_once()
    coordinator._async_push_data.assert_called_once()
    await coordinator.async_shutdown()
