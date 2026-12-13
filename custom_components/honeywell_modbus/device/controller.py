"""Shared base for the Honeywell controllers."""

from enum import StrEnum
from typing import Any, ClassVar

from modbus_connection import ModbusUnit
from modbus_connection.model import Component, Device, UpdateReport

from .const import Model

REGISTERS = "registers"
"""The one component each controller polls."""


class Controller(Device):
    """A Honeywell controller whose state lives in one holding-register component."""

    model: ClassVar[Model]
    registers_class: ClassVar[type[Component]]
    running_activities: ClassVar[frozenset[StrEnum]]
    """Activities in which a relay is driving the appliance."""

    def __init__(self, unit: ModbusUnit) -> None:
        super().__init__(unit)
        self.registers = self.registers_class(unit)

    @property
    def activity(self) -> StrEnum | None:
        """What the controller is doing; ``None`` before the first poll."""
        raise NotImplementedError

    @property
    def running(self) -> bool | None:
        """Whether a relay is driving the appliance."""
        activity = self.activity
        if activity is None:
            return None
        return activity in self.running_activities

    async def async_update(self) -> UpdateReport:
        """Read every register this library models."""
        return await self.async_poll((REGISTERS,))

    async def async_write(self, field: str, value: Any) -> None:
        """Write one register field by name.

        Raises ``ValueError`` if the value is outside what the spec allows.
        """
        await self.registers.write(field, value)
