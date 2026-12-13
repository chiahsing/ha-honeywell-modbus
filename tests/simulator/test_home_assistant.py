"""Home Assistant against the simulator, with the modbus integration's real
shared connections: both controllers added through the config flow over one
RTU-over-TCP bridge."""

from homeassistant.config_entries import SOURCE_USER, ConfigEntryState
from homeassistant.const import CONF_HOST, CONF_PORT, STATE_ON
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.setup import async_setup_component
import pytest

from custom_components.honeywell_modbus.const import (
    CONF_MODEL,
    CONF_UNIT_ID,
    DOMAIN,
    ConnectionType,
)
from custom_components.honeywell_modbus.device import Model

from ..snapshots import DEHUMIDIFIER_UNIT_ID, PURIFIER_UNIT_ID
from .conftest import LOCALHOST
from .server import RtuOverTcpServer


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(enable_custom_integrations: None) -> None:
    """Let Home Assistant load custom_components/."""


async def _add(hass: HomeAssistant, port: int, model: Model, unit_id: int) -> None:
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"next_step_id": ConnectionType.RTU_OVER_TCP.value}
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_HOST: LOCALHOST, CONF_PORT: port}
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_MODEL: model, CONF_UNIT_ID: unit_id}
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY, result


async def test_two_controllers_share_one_bridge_connection(
    hass: HomeAssistant, bus: RtuOverTcpServer, bus_port: int
) -> None:
    assert await async_setup_component(hass, "modbus", {})
    await _add(hass, bus_port, Model.H46D1217U, PURIFIER_UNIT_ID)
    await _add(hass, bus_port, Model.H46D1215, DEHUMIDIFIER_UNIT_ID)
    await hass.async_block_till_done()

    entries = hass.config_entries.async_entries(DOMAIN)
    assert [entry.state for entry in entries] == [ConfigEntryState.LOADED] * 2
    assert hass.states.get("fan.h46d1217u").state == STATE_ON
    assert hass.states.get("humidifier.h46d1215_u").attributes["humidity"] == 55
    # One TCP connection carries both unit ids.
    assert bus.clients == 1

    for entry in entries:
        assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()
