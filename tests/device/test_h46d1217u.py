"""Tests for the H46D1217U PM2.5 & CO2 controller model."""

from modbus_connection.mock import MockModbusUnit
import pytest

from custom_components.honeywell_modbus.device import (
    H46D1217U,
    Baudrate,
    DisplayPage,
    Parity,
    PurifierActivity,
    Relay4Mode,
    StandbyMode,
    StartupPage,
)

from ..snapshots import PURIFIER_RAW


@pytest.fixture
async def device(mock_modbus_unit: MockModbusUnit) -> H46D1217U:
    mock_modbus_unit.load_raw(PURIFIER_RAW)
    device = H46D1217U(mock_modbus_unit)
    await device.async_update()
    return device


async def test_decodes_registers(device: H46D1217U) -> None:
    registers = device.registers
    assert registers.power is True
    assert registers.co2 == 652
    assert registers.co2_setpoint == 1000
    assert registers.pm25 == 12
    assert registers.pm25_setpoint == 10
    assert registers.standby_mode is StandbyMode.STANDBY
    assert registers.relay4_mode is Relay4Mode.PM25_HIGH_SPEED
    assert registers.co2_filter_hours == 120
    assert registers.pm25_filter_hours == 345
    assert registers.co2_offset == -52
    assert registers.co2_hysteresis == 50
    assert registers.co2_alarm == 1200
    assert registers.pm25_offset == 5
    assert registers.pm25_hysteresis == 3
    assert registers.pm25_alarm == 30
    assert registers.startup_page is StartupPage.LAST
    assert registers.backlight_minutes == 1
    assert registers.beep is False
    assert registers.co2_filter_alarm_hours == 1000
    assert registers.pm25_filter_alarm_hours == 900
    assert registers.display_page is DisplayPage.PM25_AND_SETPOINT
    assert registers.unit_id == 1
    assert registers.baudrate is Baudrate.BAUD_19200
    assert registers.parity is Parity.EVEN


async def test_polls_in_two_blocks(
    device: H46D1217U, mock_modbus_unit: MockModbusUnit
) -> None:
    blocks = [(event.address, event.count) for event in mock_modbus_unit.read_events]
    assert blocks == [(0x00, 0x0A + 1), (0x1E, 0x33 - 0x1E + 1)]


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ({0x00: 0, 0x26: 1}, PurifierActivity.OFF),
        ({0x00: 1}, PurifierActivity.IDLE),
        ({0x00: 1, 0x26: 1}, PurifierActivity.LOW),
        ({0x00: 1, 0x24: 1}, PurifierActivity.LOW),
        ({0x00: 1, 0x25: 1}, PurifierActivity.HIGH),
        ({0x00: 1, 0x26: 1, 0x27: 1, 0x23: 0}, PurifierActivity.HIGH),
        # Relay 4 following something else is not a speed.
        ({0x00: 1, 0x27: 1, 0x23: 1}, PurifierActivity.IDLE),
    ],
)
async def test_activity(
    mock_modbus_unit: MockModbusUnit,
    raw: dict[int, int],
    expected: PurifierActivity,
) -> None:
    mock_modbus_unit.load_raw({"holding": raw})
    device = H46D1217U(mock_modbus_unit)
    await device.async_update()
    assert device.activity is expected


@pytest.mark.parametrize(
    ("field", "address", "value"),
    [
        ("pm25_setpoint", 0x07, 25),
        ("co2_setpoint", 0x02, 800),
        ("auto_off_hours", 0x1E, 19),
        ("standby_mode", 0x1F, StandbyMode.LOW_SPEED),
        ("co2_hysteresis", 0x04, 100),
        ("co2_alarm", 0x05, 1999),
        ("pm25_offset", 0x08, 50),
        ("pm25_hysteresis", 0x09, 10),
        ("pm25_alarm", 0x0A, 5),
        ("startup_page", 0x20, StartupPage.NORMAL),
        ("backlight_minutes", 0x21, 60),
        ("beep", 0x22, True),
        ("co2_filter_alarm_hours", 0x28, 1999),
        ("pm25_filter_alarm_hours", 0x2B, 1),
        ("display_page", 0x2E, DisplayPage.CO2_AND_SETPOINT),
    ],
)
async def test_write(
    device: H46D1217U,
    mock_modbus_unit: MockModbusUnit,
    field: str,
    address: int,
    value: int,
) -> None:
    await device.async_write(field, value)
    assert mock_modbus_unit.holding[address] == value


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("pm25_setpoint", 4),
        ("pm25_setpoint", 61),
        ("co2_setpoint", 1201),
        ("co2_setpoint", 805),
        ("co2_offset", -71),
        ("co2_hysteresis", 9),
        ("co2_alarm", 599),
        ("pm25_offset", 51),
        ("pm25_hysteresis", 2),
        ("pm25_alarm", 31),
        ("backlight_minutes", 61),
        ("co2_filter_alarm_hours", 0),
        ("pm25_filter_alarm_hours", 2000),
    ],
)
async def test_write_rejects_out_of_spec(
    device: H46D1217U, field: str, value: int
) -> None:
    with pytest.raises(ValueError):
        await device.async_write(field, value)


async def test_reset_filters(
    device: H46D1217U, mock_modbus_unit: MockModbusUnit
) -> None:
    await device.async_write("co2_filter_reset", True)
    await device.async_write("pm25_filter_reset", True)
    assert mock_modbus_unit.holding[0x2A] == 1
    assert mock_modbus_unit.holding[0x2D] == 1


async def test_write_negative_offset(
    device: H46D1217U, mock_modbus_unit: MockModbusUnit
) -> None:
    await device.async_write("co2_offset", -70)
    assert mock_modbus_unit.holding[0x03] == 0xFFBA
