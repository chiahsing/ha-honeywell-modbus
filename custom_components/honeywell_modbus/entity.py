"""Base entity for Honeywell controllers."""

from collections.abc import Callable, Iterable, Mapping
from typing import Any

from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity import EntityDescription
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN, MANUFACTURER, MODEL_NAMES
from .coordinator import HoneywellCoordinator
from .device import Model


class HoneywellEntity(CoordinatorEntity[HoneywellCoordinator]):
    """An entity on one controller.

    The controllers carry no serial number, so the config entry id identifies
    the device; it survives moving the controller to another bus.
    """

    _attr_has_entity_name = True

    def __init__(
        self, coordinator: HoneywellCoordinator, description: EntityDescription
    ) -> None:
        super().__init__(coordinator)
        self.entity_description = description
        entry = coordinator.config_entry
        self._attr_unique_id = f"{entry.entry_id}_{description.key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            manufacturer=MANUFACTURER,
            model=MODEL_NAMES[coordinator.controller.model],
            name=entry.title,
        )

    async def _async_write_field(self, field: str, value: Any) -> None:
        """Write one register field, then refresh."""
        await self.coordinator.async_write(lambda c: c.async_write(field, value))


def entities_for_model[D: EntityDescription, E: HoneywellEntity](
    coordinator: HoneywellCoordinator,
    descriptions: Mapping[Model, Iterable[D]],
    entity_class: Callable[[HoneywellCoordinator, D], E],
) -> list[E]:
    """Build the entities the coordinator's controller model has."""
    return [
        entity_class(coordinator, description)
        for description in descriptions.get(coordinator.controller.model, ())
    ]
