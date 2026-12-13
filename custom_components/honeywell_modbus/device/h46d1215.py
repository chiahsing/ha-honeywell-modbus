"""H46D1215/U touch LCD humidity controller (whole-house dehumidifier)."""

from typing import override

from modbus_connection.model import Component, boolean, enum, gauge, integer

from .const import (
    AUTO_OFF_HOURS,
    FILTER_HOURS_UNIT,
    FILTER_LIMIT_UNITS,
    HUMIDITY_HYSTERESIS,
    HUMIDITY_OFFSET,
    TARGET_HUMIDITY,
    Baudrate,
    HumidifierActivity,
    HumidityMode,
    Model,
    Parity,
    PowerOnState,
)
from .controller import Controller


def _validate_filter_limit(hours: float) -> int:
    """Accept a whole number of ``FILTER_HOURS_UNIT`` within the spec range."""
    return FILTER_LIMIT_UNITS.validate(hours / FILTER_HOURS_UNIT) * FILTER_HOURS_UNIT


class H46D1215Registers(Component):
    """Holding registers, per references/spec.md.

    The link settings (0x31-0x33) are read-only here: changing them from Home
    Assistant would cut the very link the write went over.
    """

    register_space = "holding"

    power = boolean(0x00, writable=True)
    humidity = integer(0x15, signed=False, unit="%")
    target_humidity = integer(0x16, signed=False, writable=TARGET_HUMIDITY.validate)
    humidity_offset = integer(0x17, writable=HUMIDITY_OFFSET.validate, unit="%")
    hysteresis = integer(
        0x18, signed=False, writable=HUMIDITY_HYSTERESIS.validate, unit="%"
    )
    auto_off_hours = integer(0x1E, signed=False, writable=AUTO_OFF_HOURS.validate)
    power_on_state = enum(0x20, PowerOnState, writable=True)
    beep = boolean(0x22, writable=True)
    mode = enum(0x23, HumidityMode, writable=True)
    output_relay_1 = boolean(0x24)
    output_relay_2 = boolean(0x25)
    output_relay_3 = boolean(0x26)
    filter_hours_limit = gauge(
        0x28, FILTER_HOURS_UNIT, signed=False, writable=_validate_filter_limit, unit="h"
    )
    filter_hours = gauge(0x29, FILTER_HOURS_UNIT, signed=False, unit="h")
    filter_reset = boolean(0x2A, writable=True)
    unit_id = integer(0x31, signed=False)
    baudrate = enum(0x32, Baudrate)
    parity = enum(0x33, Parity)


class H46D1215(Controller):
    """The humidity controller."""

    model = Model.H46D1215
    registers_class = H46D1215Registers
    registers: H46D1215Registers
    running_activities = frozenset(
        {HumidifierActivity.DRYING, HumidifierActivity.HUMIDIFYING}
    )

    @property
    @override
    def activity(self) -> HumidifierActivity | None:
        """Whether the controller is off, idle, or driving output relays 2 or 3."""
        registers = self.registers
        if registers.power is None:
            return None
        if not registers.power:
            return HumidifierActivity.OFF
        if not (registers.output_relay_2 or registers.output_relay_3):
            return HumidifierActivity.IDLE
        if registers.mode is HumidityMode.HUMIDIFY:
            return HumidifierActivity.HUMIDIFYING
        return HumidifierActivity.DRYING
