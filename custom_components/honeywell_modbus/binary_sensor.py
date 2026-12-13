"""Binary sensor platform for Honeywell controllers."""

from typing import override

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
    BinarySensorEntityDescription,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .coordinator import HoneywellConfigEntry
from .device import Model
from .entity import HoneywellEntity, entities_for_model

PARALLEL_UPDATES = 0

_RUNNING = BinarySensorEntityDescription(
    key="running",
    device_class=BinarySensorDeviceClass.RUNNING,
)

DESCRIPTIONS = {model: (_RUNNING,) for model in Model}


async def async_setup_entry(
    hass: HomeAssistant,
    entry: HoneywellConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the binary sensors."""
    async_add_entities(
        entities_for_model(entry.runtime_data, DESCRIPTIONS, HoneywellRunning)
    )


class HoneywellRunning(HoneywellEntity, BinarySensorEntity):
    """Whether a relay is driving the appliance."""

    @property
    @override
    def is_on(self) -> bool | None:
        return self.coordinator.controller.running
