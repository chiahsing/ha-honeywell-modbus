"""Select platform for Honeywell controllers."""

from dataclasses import dataclass
from enum import IntEnum
from typing import override

from homeassistant.components.select import SelectEntity, SelectEntityDescription
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .coordinator import HoneywellConfigEntry
from .device import (
    DisplayPage,
    HumidityMode,
    Model,
    PowerOnState,
    Relay4Mode,
    StandbyMode,
    StartupPage,
)
from .entity import HoneywellEntity, entities_for_model

PARALLEL_UPDATES = 1


@dataclass(frozen=True, kw_only=True)
class HoneywellSelectEntityDescription(SelectEntityDescription):
    """An enumerated register; the key names the register field."""

    enum_type: type[IntEnum]


def _describe(key: str, enum_type: type[IntEnum]) -> HoneywellSelectEntityDescription:
    return HoneywellSelectEntityDescription(
        key=key,
        translation_key=key,
        entity_category=EntityCategory.CONFIG,
        options=[member.name.lower() for member in enum_type],
        enum_type=enum_type,
    )


DESCRIPTIONS = {
    Model.H46D1215: (
        _describe("mode", HumidityMode),
        _describe("power_on_state", PowerOnState),
    ),
    Model.H46D1217U: (
        _describe("standby_mode", StandbyMode),
        _describe("relay4_mode", Relay4Mode),
        _describe("startup_page", StartupPage),
        _describe("display_page", DisplayPage),
    ),
}


async def async_setup_entry(
    hass: HomeAssistant,
    entry: HoneywellConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the selects."""
    async_add_entities(
        entities_for_model(entry.runtime_data, DESCRIPTIONS, HoneywellSelect)
    )


class HoneywellSelect(HoneywellEntity, SelectEntity):
    """A setting held in one enumerated register."""

    entity_description: HoneywellSelectEntityDescription

    @property
    @override
    def current_option(self) -> str | None:
        member = getattr(
            self.coordinator.controller.registers, self.entity_description.key
        )
        return None if member is None else member.name.lower()

    @override
    async def async_select_option(self, option: str) -> None:
        member = self.entity_description.enum_type[option.upper()]
        await self._async_write_field(self.entity_description.key, member)
