"""H46D1217U touch LCD PM2.5 & CO2 controller (air purifier)."""

from typing import override

from modbus_connection.model import Component, boolean, enum, integer

from .const import (
    AUTO_OFF_HOURS,
    BACKLIGHT_MINUTES,
    CO2_ALARM,
    CO2_HYSTERESIS,
    CO2_OFFSET,
    CO2_SETPOINT,
    FILTER_ALARM_HOURS,
    PM25_ALARM,
    PM25_HYSTERESIS,
    PM25_OFFSET,
    PM25_SETPOINT,
    Baudrate,
    DisplayPage,
    Model,
    Parity,
    PurifierActivity,
    Relay4Mode,
    StandbyMode,
    StartupPage,
)
from .controller import Controller

CO2_UNIT = "ppm"
PM25_UNIT = "µg/m³"


class H46D1217URegisters(Component):
    """Holding registers, per references/spec.md.

    CO2 and PM2.5 are also served as input registers 0x00-0x01, but the holding
    copies at 0x01 and 0x06 fall inside the block read for the set points anyway.
    The PM10, temperature and humidity registers (0x0B-0x19) are reserved. The
    link settings (0x31-0x33) are read-only here: changing them from Home
    Assistant would cut the very link the write went over.
    """

    register_space = "holding"

    power = boolean(0x00, writable=True)
    co2 = integer(0x01, signed=False, unit=CO2_UNIT)
    co2_setpoint = integer(0x02, signed=False, writable=CO2_SETPOINT.validate)
    co2_offset = integer(0x03, writable=CO2_OFFSET.validate, unit=CO2_UNIT)
    co2_hysteresis = integer(
        0x04, signed=False, writable=CO2_HYSTERESIS.validate, unit=CO2_UNIT
    )
    co2_alarm = integer(0x05, signed=False, writable=CO2_ALARM.validate, unit=CO2_UNIT)
    pm25 = integer(0x06, signed=False, unit=PM25_UNIT)
    pm25_setpoint = integer(0x07, signed=False, writable=PM25_SETPOINT.validate)
    pm25_offset = integer(0x08, writable=PM25_OFFSET.validate, unit=PM25_UNIT)
    pm25_hysteresis = integer(
        0x09, signed=False, writable=PM25_HYSTERESIS.validate, unit=PM25_UNIT
    )
    pm25_alarm = integer(
        0x0A, signed=False, writable=PM25_ALARM.validate, unit=PM25_UNIT
    )
    auto_off_hours = integer(0x1E, signed=False, writable=AUTO_OFF_HOURS.validate)
    standby_mode = enum(0x1F, StandbyMode, writable=True)
    startup_page = enum(0x20, StartupPage, writable=True)
    backlight_minutes = integer(
        0x21, signed=False, writable=BACKLIGHT_MINUTES.validate, unit="min"
    )
    beep = boolean(0x22, writable=True)
    relay4_mode = enum(0x23, Relay4Mode, writable=True)
    output_relay_1 = boolean(0x24)
    output_relay_2 = boolean(0x25)
    output_relay_3 = boolean(0x26)
    output_relay_4 = boolean(0x27)
    co2_filter_alarm_hours = integer(
        0x28, signed=False, writable=FILTER_ALARM_HOURS.validate, unit="h"
    )
    co2_filter_hours = integer(0x29, signed=False, unit="h")
    co2_filter_reset = boolean(0x2A, writable=True)
    pm25_filter_alarm_hours = integer(
        0x2B, signed=False, writable=FILTER_ALARM_HOURS.validate, unit="h"
    )
    pm25_filter_hours = integer(0x2C, signed=False, unit="h")
    pm25_filter_reset = boolean(0x2D, writable=True)
    display_page = enum(0x2E, DisplayPage, writable=True)
    unit_id = integer(0x31, signed=False)
    baudrate = enum(0x32, Baudrate)
    parity = enum(0x33, Parity)


class H46D1217U(Controller):
    """The PM2.5 & CO2 controller."""

    model = Model.H46D1217U
    registers_class = H46D1217URegisters
    registers: H46D1217URegisters
    running_activities = frozenset({PurifierActivity.LOW, PurifierActivity.HIGH})

    @property
    @override
    def activity(self) -> PurifierActivity | None:
        """The fastest speed any relay is calling for."""
        registers = self.registers
        if registers.power is None:
            return None
        if not registers.power:
            return PurifierActivity.OFF
        relay4_is_high_speed = registers.relay4_mode is Relay4Mode.PM25_HIGH_SPEED
        if registers.output_relay_2 or (
            registers.output_relay_4 and relay4_is_high_speed
        ):
            return PurifierActivity.HIGH
        if registers.output_relay_1 or registers.output_relay_3:
            return PurifierActivity.LOW
        return PurifierActivity.IDLE
