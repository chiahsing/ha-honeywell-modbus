"""Simulated H46D1215 and H46D1217U controllers.

Register addresses and write limits come from the library's register classes,
so the simulator serves exactly the map the integration reads. Whether that map
matches the spec is what tests/snapshots.py checks.

The relay logic is an approximation of what the manuals describe: a relay
closes at set point + hysteresis and opens again at the set point.
"""

import random
from typing import Any, ClassVar

from modbus_connection.model import Component, RegisterField

from custom_components.honeywell_modbus.device import (
    DisplayPage,
    HumidityMode,
    Model,
    PowerOnState,
    Relay4Mode,
    StandbyMode,
    StartupPage,
)
from custom_components.honeywell_modbus.device.const import FILTER_HOURS_UNIT
from custom_components.honeywell_modbus.device.h46d1215 import H46D1215Registers
from custom_components.honeywell_modbus.device.h46d1217u import H46D1217URegisters

from .rtu import ExceptionCode, FunctionCode, ModbusException

REGISTER_COUNT = 0x34
"""Both controllers answer 0x00-0x33 (the H46D1215 manual's 104-byte reply)."""

SECONDS_PER_HOUR = 3600
WORD_MASK = 0xFFFF

# Fan speeds the purifier's relays call for.
OFF, LOW, HIGH = range(3)


def _field(registers: type[Component], name: str) -> RegisterField[Any]:
    return registers.declared_fields[name]


class SimulatedController:
    """Holding (and optionally input) registers plus a physics step."""

    registers_class: ClassVar[type[Component]]
    input_registers: ClassVar[dict[int, str]] = {}
    """Input register address -> holding field it mirrors."""
    initial: ClassVar[dict[str, int]]
    """Field name -> raw value at start-up."""

    def __init__(self, rng: random.Random) -> None:
        self.rng = rng
        self.holding = [0] * REGISTER_COUNT
        self._writable = {
            _field(self.registers_class, name).address: field
            for name, field in self.registers_class.declared_fields.items()
            if isinstance(field, RegisterField) and field.writable
        }
        for name, raw in self.initial.items():
            self[name] = raw

    def __getitem__(self, name: str) -> int:
        return self.holding[_field(self.registers_class, name).address]

    def __setitem__(self, name: str, raw: int) -> None:
        self.holding[_field(self.registers_class, name).address] = int(raw) & WORD_MASK

    def read(self, function_code: int, address: int, count: int) -> list[int]:
        if function_code == FunctionCode.READ_INPUT_REGISTERS:
            if not self.input_registers:
                raise ModbusException(ExceptionCode.ILLEGAL_FUNCTION)
            mirrored = {a: self[name] for a, name in self.input_registers.items()}
            return [self._in_map(mirrored, a) for a in range(address, address + count)]
        if address + count > REGISTER_COUNT:
            raise ModbusException(ExceptionCode.ILLEGAL_DATA_ADDRESS)
        return self.holding[address : address + count]

    @staticmethod
    def _in_map(values: dict[int, int], address: int) -> int:
        if address not in values:
            raise ModbusException(ExceptionCode.ILLEGAL_DATA_ADDRESS)
        return values[address]

    def write(self, address: int, raw: int) -> None:
        field = self._writable.get(address)
        if field is None:
            raise ModbusException(ExceptionCode.ILLEGAL_DATA_ADDRESS)
        value = field.decode([raw])
        if value is None:
            raise ModbusException(ExceptionCode.ILLEGAL_DATA_VALUE)
        if callable(field.writable):
            try:
                field.writable(value)
            except ValueError:
                raise ModbusException(ExceptionCode.ILLEGAL_DATA_VALUE) from None
        self.holding[address] = raw
        self.on_write(field.name)

    def on_write(self, name: str) -> None:
        """React to a write, such as a reset register."""

    def step(self, seconds: float) -> None:
        """Advance the simulation by ``seconds`` of simulated time."""

    def _drift(self, name: str, toward: float, rate: float, noise: float) -> None:
        """Move a reading a fraction ``rate`` of the way to ``toward``, plus noise."""
        value = self[name]
        value += (toward - value) * rate + self.rng.uniform(-noise, noise)
        self[name] = max(0, round(value))

    @staticmethod
    def _hysteresis(on: bool, value: int, set_point: int, band: int) -> bool:
        """A relay closing at set point + band and opening at the set point."""
        return value >= set_point + band if not on else value > set_point


class SimulatedH46D1215(SimulatedController):
    registers_class = H46D1215Registers
    ambient_humidity = 75
    drying_humidity = 35
    drift_rate = 0.02
    noise = 0.6
    initial: ClassVar[dict[str, int]] = {
        "power": 1,
        "humidity": 62,
        "target_humidity": 55,
        "mode": HumidityMode.DEHUMIDIFY,
        # Factory defaults from the panel parameters.
        "hysteresis": 5,
        "power_on_state": PowerOnState.OFF,
        "beep": 1,
        "filter_hours_limit": 10,
    }

    def __init__(self, rng: random.Random) -> None:
        super().__init__(rng)
        self._run_seconds = 0.0

    def on_write(self, name: str) -> None:
        if name == "filter_reset":
            self["filter_reset"] = 0
            self["filter_hours"] = 0
            self._run_seconds = 0.0

    def step(self, seconds: float) -> None:
        on = bool(self["power"])
        relay = on and self._hysteresis(
            bool(self["output_relay_2"]),
            self["humidity"],
            self["target_humidity"],
            self["hysteresis"],
        )
        self["output_relay_1"] = on
        self["output_relay_2"] = relay
        toward = self.drying_humidity if relay else self.ambient_humidity
        self._drift("humidity", toward, self.drift_rate, self.noise)
        if relay:
            self._run_seconds += seconds
            self["filter_hours"] = int(
                self._run_seconds / SECONDS_PER_HOUR / FILTER_HOURS_UNIT
            )


class SimulatedH46D1217U(SimulatedController):
    registers_class = H46D1217URegisters
    input_registers: ClassVar[dict[int, str]] = {0x00: "co2", 0x01: "pm25"}
    outdoor_pm25 = 35
    outdoor_co2 = 1400
    clean_pm25: ClassVar[dict[int, float]] = {LOW: 4.0, HIGH: 1.0}
    """The PM2.5 reading the fan pulls toward, by speed."""
    clean_co2: ClassVar[dict[int, float]] = {LOW: 600.0, HIGH: 450.0}
    drift_rate = 0.03
    pm25_noise = 1.0
    co2_noise = 8.0
    initial: ClassVar[dict[str, int]] = {
        "power": 1,
        "co2": 652,
        "co2_setpoint": 1000,
        "pm25": 12,
        "pm25_setpoint": 10,
        # Factory defaults from the panel parameters.
        "co2_hysteresis": 50,
        "co2_alarm": 1200,
        "pm25_hysteresis": 3,
        "pm25_alarm": 30,
        "standby_mode": StandbyMode.STANDBY,
        "startup_page": StartupPage.LAST,
        "backlight_minutes": 1,
        "beep": 1,
        "relay4_mode": Relay4Mode.PM25_HIGH_SPEED,
        "co2_filter_alarm_hours": 1000,
        "pm25_filter_alarm_hours": 1000,
        "display_page": DisplayPage.CO2_AND_PM25,
    }

    def __init__(self, rng: random.Random) -> None:
        super().__init__(rng)
        self._run_seconds = {"co2": 0.0, "pm25": 0.0}

    def on_write(self, name: str) -> None:
        for kind in self._run_seconds:
            if name == f"{kind}_filter_reset":
                self[name] = 0
                self[f"{kind}_filter_hours"] = 0
                self._run_seconds[kind] = 0.0

    def step(self, seconds: float) -> None:
        on = bool(self["power"])
        pm25, co2 = self["pm25"], self["co2"]
        pm25_low = on and self._hysteresis(
            bool(self["output_relay_3"]),
            pm25,
            self["pm25_setpoint"],
            self["pm25_hysteresis"],
        )
        co2_low = on and self._hysteresis(
            bool(self["output_relay_1"]),
            co2,
            self["co2_setpoint"],
            self["co2_hysteresis"],
        )
        pm25_high = pm25_low and pm25 >= self["pm25_alarm"]
        co2_high = co2_low and co2 >= self["co2_alarm"]
        self["output_relay_1"] = co2_low
        self["output_relay_2"] = co2_high
        self["output_relay_3"] = pm25_low
        self["output_relay_4"] = self._relay4(
            on, pm25_high, pm25_low, co2_low, co2_high
        )

        pm25_speed = HIGH if pm25_high else LOW if pm25_low else OFF
        co2_speed = HIGH if co2_high else LOW if co2_low else OFF
        self._drift(
            "pm25",
            self.clean_pm25[pm25_speed] if pm25_speed else self.outdoor_pm25,
            self.drift_rate * (1 + pm25_speed),
            self.pm25_noise,
        )
        self._drift(
            "co2",
            self.clean_co2[co2_speed] if co2_speed else self.outdoor_co2,
            self.drift_rate * (1 + co2_speed),
            self.co2_noise,
        )
        for kind, running in (("pm25", pm25_low), ("co2", co2_low)):
            if running:
                self._run_seconds[kind] += seconds
                self[f"{kind}_filter_hours"] = int(
                    self._run_seconds[kind] / SECONDS_PER_HOUR
                )

    def _relay4(
        self, on: bool, pm25_high: bool, pm25_low: bool, co2_low: bool, co2_high: bool
    ) -> bool:
        """Relay 4 follows whatever register 0x23 selects."""
        alarm = self["pm25"] >= self["pm25_alarm"] or self["co2"] >= self["co2_alarm"]
        follows = {
            Relay4Mode.PM25_HIGH_SPEED: pm25_high,
            Relay4Mode.FOLLOW_POWER: on,
            Relay4Mode.FOLLOW_OUT1_TO_OUT3: co2_low or co2_high or pm25_low,
            Relay4Mode.FOLLOW_OUT1_TO_OUT2: co2_low or co2_high,
            Relay4Mode.FOLLOW_OUT3: pm25_low,
            Relay4Mode.FOLLOW_ALARM: alarm,
        }
        return follows.get(self["relay4_mode"], False)


SIMULATED_CONTROLLERS: dict[Model, type[SimulatedController]] = {
    Model.H46D1215: SimulatedH46D1215,
    Model.H46D1217U: SimulatedH46D1217U,
}
