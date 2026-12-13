"""Switch platform: on/off settings held in one register."""

from typing import Any, override

from homeassistant.components.switch import SwitchEntity, SwitchEntityDescription
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .coordinator import HoneywellConfigEntry
from .device import Model
from .entity import HoneywellEntity, entities_for_model

PARALLEL_UPDATES = 1

_BEEP = SwitchEntityDescription(
    key="beep", translation_key="beep", entity_category=EntityCategory.CONFIG
)

DESCRIPTIONS = {model: (_BEEP,) for model in Model}


async def async_setup_entry(
    hass: HomeAssistant,
    entry: HoneywellConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the switches."""
    async_add_entities(
        entities_for_model(entry.runtime_data, DESCRIPTIONS, HoneywellSwitch)
    )


class HoneywellSwitch(HoneywellEntity, SwitchEntity):
    """A setting held in one 0/1 register; the key names the register field."""

    @property
    @override
    def is_on(self) -> bool | None:
        return getattr(
            self.coordinator.controller.registers, self.entity_description.key
        )

    @override
    async def async_turn_on(self, **kwargs: Any) -> None:
        await self._async_write_field(self.entity_description.key, True)

    @override
    async def async_turn_off(self, **kwargs: Any) -> None:
        await self._async_write_field(self.entity_description.key, False)
