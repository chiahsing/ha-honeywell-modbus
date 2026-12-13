"""Tests for setting up and unloading a controller."""

from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant
from modbus_connection import ModbusTimeoutError
from modbus_connection.mock import MockModbusUnit

from custom_components.honeywell_modbus.device import Model

from ..snapshots import DEHUMIDIFIER_UNIT_ID
from .conftest import make_entry


async def test_setup_and_unload(hass: HomeAssistant, dehumidifier_entry) -> None:
    assert dehumidifier_entry.state is ConfigEntryState.LOADED
    assert await hass.config_entries.async_unload(dehumidifier_entry.entry_id)
    assert dehumidifier_entry.state is ConfigEntryState.NOT_LOADED


async def test_setup_retries_when_controller_silent(
    hass: HomeAssistant, dehumidifier_unit: MockModbusUnit
) -> None:
    dehumidifier_unit.fail_requests(ModbusTimeoutError("no answer"))
    entry = make_entry(Model.H46D1215, DEHUMIDIFIER_UNIT_ID)
    entry.add_to_hass(hass)
    await hass.config_entries.async_setup(entry.entry_id)
    assert entry.state is ConfigEntryState.SETUP_RETRY
