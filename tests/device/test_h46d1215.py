"""Tests for the H46D1215 humidity controller model."""

from modbus_connection.mock import MockModbusUnit
import pytest

from custom_components.honeywell_modbus.device import (
    H46D1215,
    Baudrate,
    HumidifierActivity,
    HumidityMode,
    Parity,
    PowerOnState,
)

from ..snapshots import DEHUMIDIFIER_RAW

RELAYS = (0x24, 0x25, 0x26)
"""Output relays 1-3."""


@pytest.fixture
async def device(mock_modbus_unit: MockModbusUnit) -> H46D1215:
    mock_modbus_unit.load_raw(DEHUMIDIFIER_RAW)
    device = H46D1215(mock_modbus_unit)
    await device.async_update()
    return device


async def test_decodes_registers(device: H46D1215) -> None:
    registers = device.registers
    assert registers.power is True
    assert registers.humidity == 62
    assert registers.target_humidity == 55
    assert registers.mode is HumidityMode.DEHUMIDIFY
    assert registers.filter_hours == 300
    assert registers.humidity_offset == -3
    assert registers.hysteresis == 5
    assert registers.power_on_state is PowerOnState.RESTORE
    assert registers.beep is True
    assert registers.filter_hours_limit == 1000
    assert registers.unit_id == 2
    assert registers.baudrate is Baudrate.BAUD_9600
    assert registers.parity is Parity.NONE


async def test_polls_in_two_blocks(
    device: H46D1215, mock_modbus_unit: MockModbusUnit
) -> None:
    blocks = [(event.address, event.count) for event in mock_modbus_unit.read_events]
    assert blocks == [(0x00, 1), (0x15, 0x33 - 0x15 + 1)]


@pytest.mark.parametrize(
    ("power", "relays", "mode", "expected"),
    [
        (0, (1, 1, 1), 0, HumidifierActivity.OFF),
        (1, (1, 0, 0), 0, HumidifierActivity.IDLE),
        (1, (1, 1, 0), 0, HumidifierActivity.DRYING),
        (1, (0, 0, 1), 0, HumidifierActivity.DRYING),
        (1, (0, 1, 0), 1, HumidifierActivity.HUMIDIFYING),
    ],
)
async def test_activity(
    mock_modbus_unit: MockModbusUnit,
    power: int,
    relays: tuple[int, int, int],
    mode: int,
    expected: HumidifierActivity,
) -> None:
    mock_modbus_unit.load_raw(
        {"holding": {0x00: power, 0x23: mode, **dict(zip(RELAYS, relays, strict=True))}}
    )
    device = H46D1215(mock_modbus_unit)
    await device.async_update()
    assert device.activity is expected
    assert device.running is (expected in H46D1215.running_activities)


async def test_activity_unknown_before_poll(mock_modbus_unit: MockModbusUnit) -> None:
    device = H46D1215(mock_modbus_unit)
    assert device.activity is None
    assert device.running is None


async def test_write_target_humidity(
    device: H46D1215, mock_modbus_unit: MockModbusUnit
) -> None:
    await device.async_write("target_humidity", 45)
    assert mock_modbus_unit.holding[0x16] == 45


@pytest.mark.parametrize("value", [29, 81, 45.5, 47])
async def test_write_target_humidity_rejects_out_of_spec(
    device: H46D1215, mock_modbus_unit: MockModbusUnit, value: float
) -> None:
    with pytest.raises(ValueError):
        await device.async_write("target_humidity", value)
    assert mock_modbus_unit.holding[0x16] == 55


async def test_write_mode_and_power(
    device: H46D1215, mock_modbus_unit: MockModbusUnit
) -> None:
    await device.async_write("mode", HumidityMode.HUMIDIFY)
    await device.async_write("power", False)
    assert mock_modbus_unit.holding[0x23] == 1
    assert mock_modbus_unit.holding[0x00] == 0


async def test_reset_filter(device: H46D1215, mock_modbus_unit: MockModbusUnit) -> None:
    await device.async_write("filter_reset", True)
    assert mock_modbus_unit.holding[0x2A] == 1


async def test_write_negative_offset(
    device: H46D1215, mock_modbus_unit: MockModbusUnit
) -> None:
    await device.async_write("humidity_offset", -9)
    assert mock_modbus_unit.holding[0x17] == 0xFFF7


async def test_write_filter_limit_in_hours(
    device: H46D1215, mock_modbus_unit: MockModbusUnit
) -> None:
    await device.async_write("filter_hours_limit", 2500)
    assert mock_modbus_unit.holding[0x28] == 25


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("humidity_offset", 10),
        ("hysteresis", 11),
        ("filter_hours_limit", 400),
        ("filter_hours_limit", 5100),
        ("filter_hours_limit", 550),
    ],
)
async def test_write_settings_reject_out_of_spec(
    device: H46D1215, field: str, value: int
) -> None:
    with pytest.raises(ValueError):
        await device.async_write(field, value)


@pytest.mark.parametrize("field", ["unit_id", "baudrate", "parity"])
async def test_link_settings_are_read_only(device: H46D1215, field: str) -> None:
    with pytest.raises(AttributeError):
        await device.async_write(field, 1)
