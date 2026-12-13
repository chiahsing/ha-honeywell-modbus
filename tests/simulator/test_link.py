"""The device library against the simulator, over tmodbus and a real socket.

This is the path a transparent network bridge takes: RTU frames carried
unchanged through TCP, opened the way Home Assistant opens them.
"""

from collections.abc import AsyncIterator

from modbus_connection import (
    IllegalDataValueError,
    IllegalFunctionError,
    ModbusSerialParams,
)
from modbus_connection.tmodbus import ModbusConnection
import pytest

from custom_components.honeywell_modbus.device import H46D1215, H46D1217U

from ..snapshots import DEHUMIDIFIER_UNIT_ID, PURIFIER_UNIT_ID
from .conftest import LOCALHOST

TARGET_HUMIDITY_ADDRESS = 0x16
OUT_OF_SPEC_HUMIDITY = 90


@pytest.fixture
async def connection(bus_port: int) -> AsyncIterator[ModbusConnection]:
    connection = ModbusConnection(
        ModbusSerialParams(device=f"socket://{LOCALHOST}:{bus_port}")
    )
    yield connection
    await connection.close()


async def test_reads_both_controllers(connection: ModbusConnection) -> None:
    dehumidifier = H46D1215(connection.for_unit(DEHUMIDIFIER_UNIT_ID))
    purifier = H46D1217U(connection.for_unit(PURIFIER_UNIT_ID))
    assert (await dehumidifier.async_update()).complete
    assert (await purifier.async_update()).complete
    assert dehumidifier.registers.target_humidity == 55
    assert purifier.registers.pm25_setpoint == 10


async def test_writes_round_trip(connection: ModbusConnection) -> None:
    dehumidifier = H46D1215(connection.for_unit(DEHUMIDIFIER_UNIT_ID))
    await dehumidifier.async_write("target_humidity", 45)
    await dehumidifier.async_write("power", False)
    await dehumidifier.async_update()
    assert dehumidifier.registers.target_humidity == 45
    assert dehumidifier.registers.power is False


async def test_controller_refuses_out_of_spec_value(
    connection: ModbusConnection,
) -> None:
    unit = connection.for_unit(DEHUMIDIFIER_UNIT_ID)
    with pytest.raises(IllegalDataValueError):
        await unit.write_register(TARGET_HUMIDITY_ADDRESS, OUT_OF_SPEC_HUMIDITY)


async def test_input_registers_only_on_purifier(connection: ModbusConnection) -> None:
    assert await connection.for_unit(PURIFIER_UNIT_ID).read_input_registers(0, 2) == [
        652,
        12,
    ]
    with pytest.raises(IllegalFunctionError):
        await connection.for_unit(DEHUMIDIFIER_UNIT_ID).read_input_registers(0, 2)


async def test_unsupported_function_is_refused_and_link_recovers(
    connection: ModbusConnection,
) -> None:
    unit = connection.for_unit(PURIFIER_UNIT_ID)
    with pytest.raises(IllegalFunctionError):
        await unit.write_coil(0, True)
    assert await unit.read_holding_registers(0, 1) == [1]
