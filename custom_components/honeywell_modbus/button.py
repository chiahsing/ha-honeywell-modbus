"""Button platform: reset the filter run-time counters."""

from typing import override

from homeassistant.components.button import ButtonEntity, ButtonEntityDescription
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .coordinator import HoneywellConfigEntry
from .device import Model
from .entity import HoneywellEntity, entities_for_model

PARALLEL_UPDATES = 1


def _reset(field: str) -> ButtonEntityDescription:
    """A button writing 1 to a reset register; the key names its field."""
    return ButtonEntityDescription(
        key=field, translation_key=field, entity_category=EntityCategory.CONFIG
    )


DESCRIPTIONS = {
    Model.H46D1215: (_reset("filter_reset"),),
    Model.H46D1217U: (_reset("co2_filter_reset"), _reset("pm25_filter_reset")),
}


async def async_setup_entry(
    hass: HomeAssistant,
    entry: HoneywellConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the buttons."""
    async_add_entities(
        entities_for_model(entry.runtime_data, DESCRIPTIONS, HoneywellButton)
    )


class HoneywellButton(HoneywellEntity, ButtonEntity):
    """Reset a filter counter."""

    @override
    async def async_press(self) -> None:
        await self._async_write_field(self.entity_description.key, True)
