"""Fixtures for the Home Assistant side of the tests.

The modbus integration's unit handout is swapped for modbus-connection's
in-memory mock, so these tests run with no bus at all. The simulator tests
cover the real link.
"""

from collections.abc import AsyncIterator, Generator
from contextlib import asynccontextmanager
from typing import Any
from unittest.mock import patch

from homeassistant.const import CONF_DEVICE
from homeassistant.core import HomeAssistant
from modbus_connection.mock import MockModbusConnection, MockModbusUnit
import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.honeywell_modbus.connection import unique_id
from custom_components.honeywell_modbus.const import (
    CONF_BAUDRATE,
    CONF_CONNECTION_TYPE,
    CONF_MODEL,
    CONF_PARITY,
    CONF_UNIT_ID,
    DOMAIN,
    MODEL_NAMES,
    ConnectionType,
)
from custom_components.honeywell_modbus.device import Model

from ..snapshots import (
    DEHUMIDIFIER_RAW,
    DEHUMIDIFIER_UNIT_ID,
    PURIFIER_RAW,
    PURIFIER_UNIT_ID,
)

SERIAL_CONNECTION = {
    CONF_CONNECTION_TYPE: ConnectionType.SERIAL,
    CONF_DEVICE: "/dev/ttyUSB0",
    CONF_BAUDRATE: 9600,
    CONF_PARITY: "N",
}


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(enable_custom_integrations: None) -> None:
    """Let Home Assistant load custom_components/."""


@pytest.fixture
def dehumidifier_unit(mock_modbus_connection: MockModbusConnection) -> MockModbusUnit:
    unit = mock_modbus_connection.for_unit(DEHUMIDIFIER_UNIT_ID)
    unit.load_raw(DEHUMIDIFIER_RAW)
    return unit


@pytest.fixture
def purifier_unit(mock_modbus_connection: MockModbusConnection) -> MockModbusUnit:
    unit = mock_modbus_connection.for_unit(PURIFIER_UNIT_ID)
    unit.load_raw(PURIFIER_RAW)
    return unit


@pytest.fixture(autouse=True)
def mock_modbus_units(
    mock_modbus_connection: MockModbusConnection,
) -> Generator[None]:
    """Hand out units of the in-memory connection instead of a real bus."""

    def get_unit(hass: HomeAssistant, entry: Any, params: Any, unit_id: int):
        return mock_modbus_connection.for_unit(unit_id)

    @asynccontextmanager
    async def get_temporary_unit(
        hass: HomeAssistant, params: Any, unit_id: int
    ) -> AsyncIterator[MockModbusUnit]:
        yield mock_modbus_connection.for_unit(unit_id)

    with (
        patch("custom_components.honeywell_modbus.async_get_unit", get_unit),
        patch(
            "custom_components.honeywell_modbus.config_flow.async_get_temporary_unit",
            get_temporary_unit,
        ),
    ):
        yield


def make_entry(model: Model, unit_id: int) -> MockConfigEntry:
    data = {**SERIAL_CONNECTION, CONF_MODEL: model, CONF_UNIT_ID: unit_id}
    return MockConfigEntry(
        domain=DOMAIN,
        title=MODEL_NAMES[model],
        data=data,
        unique_id=unique_id(data),
    )


@pytest.fixture
async def dehumidifier_entry(
    hass: HomeAssistant, dehumidifier_unit: MockModbusUnit
) -> MockConfigEntry:
    entry = make_entry(Model.H46D1215, DEHUMIDIFIER_UNIT_ID)
    entry.add_to_hass(hass)
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


@pytest.fixture
async def purifier_entry(
    hass: HomeAssistant, purifier_unit: MockModbusUnit
) -> MockConfigEntry:
    entry = make_entry(Model.H46D1217U, PURIFIER_UNIT_ID)
    entry.add_to_hass(hass)
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry
