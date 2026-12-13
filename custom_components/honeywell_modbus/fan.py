"""Fan platform: the H46D1217U PM2.5 & CO2 controller.

The controller picks the fan speed from its relays, so the entity only turns
the controller on and off; the speed it runs at is the activity sensor.
"""

from typing import Any, override

from homeassistant.components.fan import (
    FanEntity,
    FanEntityDescription,
    FanEntityFeature,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .coordinator import HoneywellConfigEntry
from .device import Model
from .entity import HoneywellEntity, entities_for_model

PARALLEL_UPDATES = 1

DESCRIPTIONS = {
    Model.H46D1217U: (FanEntityDescription(key="fan", name=None),),
}


async def async_setup_entry(
    hass: HomeAssistant,
    entry: HoneywellConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the fan."""
    async_add_entities(
        entities_for_model(entry.runtime_data, DESCRIPTIONS, HoneywellFan)
    )


class HoneywellFan(HoneywellEntity, FanEntity):
    """The PM2.5 & CO2 controller as an on/off fan."""

    _attr_supported_features = FanEntityFeature.TURN_ON | FanEntityFeature.TURN_OFF

    @property
    @override
    def is_on(self) -> bool | None:
        return self.coordinator.controller.registers.power

    @override
    async def async_turn_on(
        self,
        percentage: int | None = None,
        preset_mode: str | None = None,
        **kwargs: Any,
    ) -> None:
        await self._async_write_field("power", True)

    @override
    async def async_turn_off(self, **kwargs: Any) -> None:
        await self._async_write_field("power", False)
