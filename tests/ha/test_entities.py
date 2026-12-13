"""Tests for the entities each controller exposes."""

from datetime import timedelta

from homeassistant.components.button import SERVICE_PRESS
from homeassistant.components.fan import DOMAIN as FAN_DOMAIN
from homeassistant.components.humidifier import (
    ATTR_ACTION,
    ATTR_CURRENT_HUMIDITY,
    ATTR_HUMIDITY,
    DOMAIN as HUMIDIFIER_DOMAIN,
    SERVICE_SET_HUMIDITY,
)
from homeassistant.components.number import (
    ATTR_VALUE,
    DOMAIN as NUMBER_DOMAIN,
    SERVICE_SET_VALUE,
)
from homeassistant.components.select import (
    ATTR_OPTION,
    DOMAIN as SELECT_DOMAIN,
    SERVICE_SELECT_OPTION,
)
from homeassistant.components.switch import DOMAIN as SWITCH_DOMAIN
from homeassistant.const import (
    ATTR_ENTITY_ID,
    SERVICE_TURN_OFF,
    SERVICE_TURN_ON,
    STATE_OFF,
    STATE_ON,
    STATE_UNAVAILABLE,
)
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from homeassistant.util import dt as dt_util
from modbus_connection import IllegalDataAddressError, ModbusTimeoutError
from modbus_connection.mock import MockModbusUnit
import pytest
from pytest_homeassistant_custom_component.common import async_fire_time_changed

from custom_components.honeywell_modbus.const import SCAN_INTERVAL

BUTTON_DOMAIN = "button"

DEHUMIDIFIER = "humidifier.h46d1215_u"
PURIFIER = "fan.h46d1217u"


@pytest.mark.usefixtures("dehumidifier_entry")
async def test_dehumidifier_states(hass: HomeAssistant) -> None:
    state = hass.states.get(DEHUMIDIFIER)
    assert state.state == STATE_ON
    assert state.attributes[ATTR_HUMIDITY] == 55
    assert state.attributes[ATTR_CURRENT_HUMIDITY] == 62
    assert state.attributes[ATTR_ACTION] == "drying"
    assert state.attributes["target_humidity_step"] == 5
    assert hass.states.get("sensor.h46d1215_u_humidity").state == "62"
    assert hass.states.get("sensor.h46d1215_u_filter_run_time").state == "300"
    assert hass.states.get("binary_sensor.h46d1215_u_running").state == STATE_ON
    assert hass.states.get("select.h46d1215_u_mode").state == "dehumidify"
    assert hass.states.get("number.h46d1215_u_humidity_offset").state == "-3"
    assert hass.states.get("number.h46d1215_u_hysteresis").state == "5"
    limit = hass.states.get("number.h46d1215_u_filter_run_time_limit")
    assert limit.state == "1000"
    assert (limit.attributes["min"], limit.attributes["max"]) == (500, 5000)
    assert limit.attributes["step"] == 100
    assert hass.states.get("select.h46d1215_u_after_power_returns").state == "restore"
    assert hass.states.get("switch.h46d1215_u_touch_sound").state == STATE_ON
    assert hass.states.get("sensor.h46d1215_u_rs485_address").state == "2"
    assert hass.states.get("sensor.h46d1215_u_baud_rate").state == "9600"
    assert hass.states.get("sensor.h46d1215_u_parity").state == "none"
    # The air purifier's entities do not appear on the dehumidifier.
    assert hass.states.get("sensor.h46d1215_u_co2") is None


@pytest.mark.usefixtures("purifier_entry")
async def test_purifier_states(hass: HomeAssistant) -> None:
    assert hass.states.get(PURIFIER).state == STATE_ON
    assert hass.states.get("sensor.h46d1217u_carbon_dioxide").state == "652"
    assert hass.states.get("sensor.h46d1217u_pm2_5").state == "12"
    assert hass.states.get("sensor.h46d1217u_fan_speed").state == "low"
    assert hass.states.get("sensor.h46d1217u_pm2_5_relay_run_time").state == "345"
    assert hass.states.get("number.h46d1217u_pm2_5_set_point").state == "10"
    co2_setpoint = hass.states.get("number.h46d1217u_co2_set_point")
    assert co2_setpoint.state == "1000"
    assert co2_setpoint.attributes["step"] == 10
    assert hass.states.get("select.h46d1217u_relay_4_function").state == (
        "pm25_high_speed"
    )
    assert hass.states.get("binary_sensor.h46d1217u_running").state == STATE_ON
    assert hass.states.get("number.h46d1217u_co2_offset").state == "-52"
    assert hass.states.get("number.h46d1217u_co2_hysteresis").state == "50"
    assert hass.states.get("number.h46d1217u_co2_alarm_level").state == "1200"
    assert hass.states.get("number.h46d1217u_pm2_5_offset").state == "5"
    assert hass.states.get("number.h46d1217u_pm2_5_hysteresis").state == "3"
    assert hass.states.get("number.h46d1217u_pm2_5_alarm_level").state == "30"
    assert hass.states.get("number.h46d1217u_backlight_time").state == "1"
    assert hass.states.get("number.h46d1217u_co2_filter_alarm").state == "1000"
    assert hass.states.get("number.h46d1217u_pm2_5_filter_alarm").state == "900"
    assert hass.states.get("select.h46d1217u_page_after_power_on").state == "last"
    assert hass.states.get("select.h46d1217u_screen_shows").state == (
        "pm25_and_setpoint"
    )
    assert hass.states.get("switch.h46d1217u_touch_sound").state == STATE_OFF
    assert hass.states.get("sensor.h46d1217u_baud_rate").state == "19200"
    assert hass.states.get("sensor.h46d1217u_parity").state == "even"
    assert hass.states.get("humidifier.h46d1217u") is None


@pytest.mark.usefixtures("dehumidifier_entry")
async def test_dehumidifier_controls(
    hass: HomeAssistant, dehumidifier_unit: MockModbusUnit
) -> None:
    await hass.services.async_call(
        HUMIDIFIER_DOMAIN,
        SERVICE_SET_HUMIDITY,
        {ATTR_ENTITY_ID: DEHUMIDIFIER, ATTR_HUMIDITY: 45},
        blocking=True,
    )
    await hass.services.async_call(
        HUMIDIFIER_DOMAIN,
        SERVICE_TURN_OFF,
        {ATTR_ENTITY_ID: DEHUMIDIFIER},
        blocking=True,
    )
    await hass.services.async_call(
        SELECT_DOMAIN,
        SERVICE_SELECT_OPTION,
        {ATTR_ENTITY_ID: "select.h46d1215_u_mode", ATTR_OPTION: "humidify"},
        blocking=True,
    )
    await hass.services.async_call(
        BUTTON_DOMAIN,
        SERVICE_PRESS,
        {ATTR_ENTITY_ID: "button.h46d1215_u_reset_filter_run_time"},
        blocking=True,
    )
    assert dehumidifier_unit.holding[0x16] == 45
    assert dehumidifier_unit.holding[0x00] == 0
    assert dehumidifier_unit.holding[0x23] == 1
    assert dehumidifier_unit.holding[0x2A] == 1

    await hass.services.async_call(
        NUMBER_DOMAIN,
        SERVICE_SET_VALUE,
        {
            ATTR_ENTITY_ID: "number.h46d1215_u_filter_run_time_limit",
            ATTR_VALUE: 2500,
        },
        blocking=True,
    )
    await hass.services.async_call(
        NUMBER_DOMAIN,
        SERVICE_SET_VALUE,
        {ATTR_ENTITY_ID: "number.h46d1215_u_humidity_offset", ATTR_VALUE: -9},
        blocking=True,
    )
    await hass.services.async_call(
        SELECT_DOMAIN,
        SERVICE_SELECT_OPTION,
        {ATTR_ENTITY_ID: "select.h46d1215_u_after_power_returns", ATTR_OPTION: "off"},
        blocking=True,
    )
    await hass.services.async_call(
        SWITCH_DOMAIN,
        SERVICE_TURN_OFF,
        {ATTR_ENTITY_ID: "switch.h46d1215_u_touch_sound"},
        blocking=True,
    )
    assert dehumidifier_unit.holding[0x28] == 25
    assert dehumidifier_unit.holding[0x17] == 0xFFF7
    assert dehumidifier_unit.holding[0x20] == 1
    assert dehumidifier_unit.holding[0x22] == 0

    await hass.async_block_till_done()
    state = hass.states.get(DEHUMIDIFIER)
    assert state.state == STATE_OFF
    assert state.attributes[ATTR_HUMIDITY] == 45
    assert state.attributes[ATTR_ACTION] == "off"


@pytest.mark.usefixtures("purifier_entry")
async def test_purifier_controls(
    hass: HomeAssistant, purifier_unit: MockModbusUnit
) -> None:
    await hass.services.async_call(
        FAN_DOMAIN, SERVICE_TURN_OFF, {ATTR_ENTITY_ID: PURIFIER}, blocking=True
    )
    assert purifier_unit.holding[0x00] == 0
    await hass.services.async_call(
        FAN_DOMAIN, SERVICE_TURN_ON, {ATTR_ENTITY_ID: PURIFIER}, blocking=True
    )
    assert purifier_unit.holding[0x00] == 1
    await hass.services.async_call(
        NUMBER_DOMAIN,
        SERVICE_SET_VALUE,
        {ATTR_ENTITY_ID: "number.h46d1217u_pm2_5_set_point", ATTR_VALUE: 25},
        blocking=True,
    )
    assert purifier_unit.holding[0x07] == 25
    await hass.services.async_call(
        SELECT_DOMAIN,
        SERVICE_SELECT_OPTION,
        {ATTR_ENTITY_ID: "select.h46d1217u_below_set_points", ATTR_OPTION: "low_speed"},
        blocking=True,
    )
    assert purifier_unit.holding[0x1F] == 1
    await hass.services.async_call(
        SELECT_DOMAIN,
        SERVICE_SELECT_OPTION,
        {
            ATTR_ENTITY_ID: "select.h46d1217u_screen_shows",
            ATTR_OPTION: "co2_and_setpoint",
        },
        blocking=True,
    )
    assert purifier_unit.holding[0x2E] == 1
    await hass.services.async_call(
        SWITCH_DOMAIN,
        SERVICE_TURN_ON,
        {ATTR_ENTITY_ID: "switch.h46d1217u_touch_sound"},
        blocking=True,
    )
    assert purifier_unit.holding[0x22] == 1


@pytest.mark.usefixtures("dehumidifier_entry", "purifier_entry")
@pytest.mark.parametrize(
    ("entity_id", "value"),
    [
        ("number.h46d1217u_pm2_5_set_point", 61),
        ("number.h46d1217u_co2_offset", -71),
        # Within range but off the 10 ppm step.
        ("number.h46d1217u_co2_set_point", 805),
        ("number.h46d1215_u_filter_run_time_limit", 5100),
        # Within range but off the 100 h step.
        ("number.h46d1215_u_filter_run_time_limit", 550),
    ],
)
async def test_number_rejects_out_of_spec(
    hass: HomeAssistant, entity_id: str, value: int
) -> None:
    with pytest.raises(ServiceValidationError):
        await hass.services.async_call(
            NUMBER_DOMAIN,
            SERVICE_SET_VALUE,
            {ATTR_ENTITY_ID: entity_id, ATTR_VALUE: value},
            blocking=True,
        )


@pytest.mark.usefixtures("purifier_entry")
async def test_write_failure_raises(
    hass: HomeAssistant, purifier_unit: MockModbusUnit
) -> None:
    purifier_unit.fail_write(0x00, ModbusTimeoutError("no answer"))
    with pytest.raises(HomeAssistantError, match="no answer"):
        await hass.services.async_call(
            FAN_DOMAIN, SERVICE_TURN_OFF, {ATTR_ENTITY_ID: PURIFIER}, blocking=True
        )


@pytest.mark.usefixtures("purifier_entry")
async def test_unavailable_while_silent(
    hass: HomeAssistant,
    purifier_unit: MockModbusUnit,
    caplog: pytest.LogCaptureFixture,
) -> None:
    purifier_unit.fail_requests(ModbusTimeoutError("no answer"))
    async_fire_time_changed(
        hass, dt_util.utcnow() + SCAN_INTERVAL + timedelta(seconds=1)
    )
    await hass.async_block_till_done()
    assert hass.states.get(PURIFIER).state == STATE_UNAVAILABLE
    # The log names the cause, not just that the read failed.
    assert "Could not read the controller: " in caplog.text
    assert "no answer" in caplog.text

    purifier_unit.fail_requests(None)
    async_fire_time_changed(
        hass, dt_util.utcnow() + 2 * SCAN_INTERVAL + timedelta(seconds=2)
    )
    await hass.async_block_till_done()
    assert hass.states.get(PURIFIER).state == STATE_ON


@pytest.mark.usefixtures("dehumidifier_entry")
async def test_target_humidity_off_step_is_rejected(
    hass: HomeAssistant, dehumidifier_unit: MockModbusUnit
) -> None:
    with pytest.raises(ServiceValidationError):
        await hass.services.async_call(
            HUMIDIFIER_DOMAIN,
            SERVICE_SET_HUMIDITY,
            {ATTR_ENTITY_ID: DEHUMIDIFIER, ATTR_HUMIDITY: 47},
            blocking=True,
        )
    assert dehumidifier_unit.holding[0x16] == 55


@pytest.mark.usefixtures("dehumidifier_entry")
async def test_partial_read_failure_names_the_block(
    hass: HomeAssistant,
    dehumidifier_unit: MockModbusUnit,
    caplog: pytest.LogCaptureFixture,
) -> None:
    dehumidifier_unit.fail_read(0x29, IllegalDataAddressError("reserved address"))
    async_fire_time_changed(
        hass, dt_util.utcnow() + SCAN_INTERVAL + timedelta(seconds=1)
    )
    await hass.async_block_till_done()
    assert hass.states.get(DEHUMIDIFIER).state == STATE_UNAVAILABLE
    assert "Could not read the controller: " in caplog.text
    assert "reserved address" in caplog.text
