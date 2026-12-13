"""Tests for adding and reconfiguring a controller."""

from homeassistant.config_entries import SOURCE_USER
from homeassistant.const import CONF_DEVICE, CONF_HOST, CONF_PORT
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.helpers import entity_registry as er
from modbus_connection import ModbusTimeoutError
from modbus_connection.mock import MockModbusUnit
import pytest

from custom_components.honeywell_modbus.const import (
    CONF_BAUDRATE,
    CONF_CONNECTION_TYPE,
    CONF_MODEL,
    CONF_PARITY,
    CONF_UNIT_ID,
    DEFAULT_RTU_OVER_TCP_PORT,
    DOMAIN,
    ConnectionType,
)
from custom_components.honeywell_modbus.device import Model

from ..snapshots import DEHUMIDIFIER_UNIT_ID, PURIFIER_UNIT_ID

SERIAL_INPUT = {CONF_DEVICE: "/dev/ttyUSB0", CONF_BAUDRATE: "9600", CONF_PARITY: "N"}
BRIDGE_INPUT = {CONF_HOST: "rs485-bridge.local", CONF_PORT: DEFAULT_RTU_OVER_TCP_PORT}


async def _start(hass: HomeAssistant, connection_type: ConnectionType) -> str:
    """Open the flow and choose a connection type; return the flow id."""
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}
    )
    assert result["type"] is FlowResultType.MENU
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"next_step_id": connection_type.value}
    )
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == connection_type.value
    return result["flow_id"]


@pytest.mark.usefixtures("dehumidifier_unit")
async def test_add_over_serial(hass: HomeAssistant) -> None:
    flow_id = await _start(hass, ConnectionType.SERIAL)
    result = await hass.config_entries.flow.async_configure(flow_id, SERIAL_INPUT)
    assert result["step_id"] == "device"
    result = await hass.config_entries.flow.async_configure(
        flow_id, {CONF_MODEL: Model.H46D1215, CONF_UNIT_ID: DEHUMIDIFIER_UNIT_ID}
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["title"] == "H46D1215/U"
    assert result["data"] == {
        CONF_CONNECTION_TYPE: ConnectionType.SERIAL,
        CONF_DEVICE: "/dev/ttyUSB0",
        CONF_BAUDRATE: 9600,
        CONF_PARITY: "N",
        CONF_MODEL: Model.H46D1215,
        CONF_UNIT_ID: DEHUMIDIFIER_UNIT_ID,
    }
    assert result["result"].unique_id == "serial//dev/ttyUSB0#2"


@pytest.mark.usefixtures("purifier_unit")
async def test_add_over_network_bridge(hass: HomeAssistant) -> None:
    flow_id = await _start(hass, ConnectionType.RTU_OVER_TCP)
    await hass.config_entries.flow.async_configure(flow_id, BRIDGE_INPUT)
    result = await hass.config_entries.flow.async_configure(
        flow_id, {CONF_MODEL: Model.H46D1217U, CONF_UNIT_ID: PURIFIER_UNIT_ID}
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["result"].unique_id == (
        f"serial/socket://rs485-bridge.local:{DEFAULT_RTU_OVER_TCP_PORT}#1"
    )


async def test_controller_not_answering(
    hass: HomeAssistant, purifier_unit: MockModbusUnit
) -> None:
    purifier_unit.fail_requests(ModbusTimeoutError("no answer"))
    flow_id = await _start(hass, ConnectionType.SERIAL)
    await hass.config_entries.flow.async_configure(flow_id, SERIAL_INPUT)
    device_input = {CONF_MODEL: Model.H46D1217U, CONF_UNIT_ID: PURIFIER_UNIT_ID}
    result = await hass.config_entries.flow.async_configure(flow_id, device_input)
    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {"base": "cannot_connect"}

    purifier_unit.fail_requests(None)
    result = await hass.config_entries.flow.async_configure(flow_id, device_input)
    assert result["type"] is FlowResultType.CREATE_ENTRY


async def test_already_configured(hass: HomeAssistant, dehumidifier_entry) -> None:
    flow_id = await _start(hass, ConnectionType.SERIAL)
    await hass.config_entries.flow.async_configure(flow_id, SERIAL_INPUT)
    result = await hass.config_entries.flow.async_configure(
        flow_id, {CONF_MODEL: Model.H46D1215, CONF_UNIT_ID: DEHUMIDIFIER_UNIT_ID}
    )
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "already_configured"


async def test_reconfigure_moves_to_network_bridge(
    hass: HomeAssistant, dehumidifier_entry, entity_registry: er.EntityRegistry
) -> None:
    entities_before = er.async_entries_for_config_entry(
        entity_registry, dehumidifier_entry.entry_id
    )
    result = await dehumidifier_entry.start_reconfigure_flow(hass)
    assert result["type"] is FlowResultType.MENU
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"next_step_id": ConnectionType.RTU_OVER_TCP.value}
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], BRIDGE_INPUT
    )
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "reconfigure_successful"
    assert dehumidifier_entry.data == {
        CONF_CONNECTION_TYPE: ConnectionType.RTU_OVER_TCP,
        **BRIDGE_INPUT,
        CONF_MODEL: Model.H46D1215,
        CONF_UNIT_ID: DEHUMIDIFIER_UNIT_ID,
    }
    assert dehumidifier_entry.unique_id.startswith("serial/socket://")

    await hass.async_block_till_done()
    entities_after = er.async_entries_for_config_entry(
        entity_registry, dehumidifier_entry.entry_id
    )
    assert {e.entity_id for e in entities_after} == {
        e.entity_id for e in entities_before
    }
