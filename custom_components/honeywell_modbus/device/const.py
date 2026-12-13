"""Value types and limits from the Honeywell controller specs (references/spec.md)."""

from dataclasses import dataclass
from enum import IntEnum, StrEnum


@dataclass(frozen=True)
class ValueRange:
    """An inclusive range a writable register accepts, in steps from the minimum."""

    minimum: int
    maximum: int
    step: int = 1

    def validate(self, value: float) -> int:
        """Return ``value`` as an int, or raise ``ValueError`` if not allowed."""
        number = int(value)
        if (
            number != value
            or not self.minimum <= number <= self.maximum
            or (number - self.minimum) % self.step
        ):
            raise ValueError(
                f"{value} is not in [{self.minimum}, {self.maximum}]"
                f" in steps of {self.step}"
            )
        return number


class Model(StrEnum):
    """Supported controller models."""

    H46D1215 = "h46d1215"
    """Humidity controller driving a whole-house dehumidifier."""

    H46D1217U = "h46d1217u"
    """PM2.5 & CO2 controller driving an air purifier."""


class Baudrate(IntEnum):
    """Register 0x32 on both controllers: the RS485 line speed."""

    BAUD_9600 = 0
    BAUD_19200 = 1
    BAUD_38400 = 2
    BAUD_57600 = 3
    BAUD_115200 = 4


BAUD_RATES = {
    Baudrate.BAUD_9600: 9600,
    Baudrate.BAUD_19200: 19200,
    Baudrate.BAUD_38400: 38400,
    Baudrate.BAUD_57600: 57600,
    Baudrate.BAUD_115200: 115200,
}
"""Bits per second for each register 0x32 code."""


class Parity(IntEnum):
    """Register 0x33 on both controllers: the RS485 parity."""

    NONE = 0
    EVEN = 1
    ODD = 2


class PowerOnState(IntEnum):
    """H46D1215 register 0x20: the state after power returns."""

    OFF = 1
    RESTORE = 2


class HumidityMode(IntEnum):
    """H46D1215 register 0x23."""

    DEHUMIDIFY = 0
    HUMIDIFY = 1


class StandbyMode(IntEnum):
    """H46D1217U register 0x1F: what the fan does below the set points."""

    STANDBY = 0
    LOW_SPEED = 1


class StartupPage(IntEnum):
    """H46D1217U register 0x20: the page shown after power-on."""

    NORMAL = 0
    LAST = 1


class DisplayPage(IntEnum):
    """H46D1217U register 0x2E: what the screen shows."""

    CO2_AND_PM25 = 0
    CO2_AND_SETPOINT = 1
    PM25_AND_SETPOINT = 2


class Relay4Mode(IntEnum):
    """H46D1217U register 0x23: what drives relay 4."""

    PM25_HIGH_SPEED = 0
    FOLLOW_POWER = 1
    FOLLOW_OUT1_TO_OUT3 = 2
    FOLLOW_OUT1_TO_OUT2 = 3
    FOLLOW_OUT3 = 4
    FOLLOW_ALARM = 5


class HumidifierActivity(StrEnum):
    """What the H46D1215 is doing right now."""

    OFF = "off"
    IDLE = "idle"
    DRYING = "drying"
    HUMIDIFYING = "humidifying"


class PurifierActivity(StrEnum):
    """What the H46D1217U fan relays are doing right now."""

    OFF = "off"
    IDLE = "idle"
    LOW = "low"
    HIGH = "high"


# Both controllers.
AUTO_OFF_HOURS = ValueRange(0, 19)

# H46D1215
TARGET_HUMIDITY = ValueRange(30, 80, step=5)
"""The controller only takes the target in steps of 5 %."""
HUMIDITY_OFFSET = ValueRange(-9, 9)
HUMIDITY_HYSTERESIS = ValueRange(0, 10)
FILTER_HOURS_UNIT = 100
"""Register 0x28/0x29 count in units of 100 hours."""
FILTER_LIMIT_UNITS = ValueRange(5, 50)
"""Register 0x28, in units of ``FILTER_HOURS_UNIT``."""

# H46D1217U
CO2_SETPOINT = ValueRange(400, 1200, step=10)
"""The controller only takes the CO2 set point in steps of 10 ppm."""
CO2_OFFSET = ValueRange(-70, 70)
CO2_HYSTERESIS = ValueRange(10, 100)
CO2_ALARM = ValueRange(600, 1999)
PM25_SETPOINT = ValueRange(5, 60)
PM25_OFFSET = ValueRange(-50, 50)
PM25_HYSTERESIS = ValueRange(3, 10)
PM25_ALARM = ValueRange(5, 30)
BACKLIGHT_MINUTES = ValueRange(0, 60)
FILTER_ALARM_HOURS = ValueRange(1, 1999)
