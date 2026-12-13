"""Humidifier platform: the H46D1215 humidity controller."""

from typing import Any, override

from homeassistant.components.humidifier import (
    HumidifierAction,
    HumidifierDeviceClass,
    HumidifierEntity,
    HumidifierEntityDescription,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .coordinator import HoneywellConfigEntry
from .device import H46D1215, HumidifierActivity, Model
from .device.const import TARGET_HUMIDITY
from .entity import HoneywellEntity, entities_for_model

PARALLEL_UPDATES = 1

ACTIONS = {
    HumidifierActivity.OFF: HumidifierAction.OFF,
    HumidifierActivity.IDLE: HumidifierAction.IDLE,
    HumidifierActivity.DRYING: HumidifierAction.DRYING,
    HumidifierActivity.HUMIDIFYING: HumidifierAction.HUMIDIFYING,
}

DESCRIPTIONS = {
    Model.H46D1215: (
        HumidifierEntityDescription(
            key="humidifier",
            name=None,
            device_class=HumidifierDeviceClass.DEHUMIDIFIER,
        ),
    ),
}


async def async_setup_entry(
    hass: HomeAssistant,
    entry: HoneywellConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the humidifier."""
    async_add_entities(
        entities_for_model(entry.runtime_data, DESCRIPTIONS, HoneywellHumidifier)
    )


class HoneywellHumidifier(HoneywellEntity, HumidifierEntity):
    """The humidity controller as a humidifier entity."""

    _attr_min_humidity = TARGET_HUMIDITY.minimum
    _attr_max_humidity = TARGET_HUMIDITY.maximum
    _attr_target_humidity_step = TARGET_HUMIDITY.step

    @property
    def _controller(self) -> H46D1215:
        controller = self.coordinator.controller
        assert isinstance(controller, H46D1215)
        return controller

    @property
    @override
    def is_on(self) -> bool | None:
        return self._controller.registers.power

    @property
    @override
    def action(self) -> HumidifierAction | None:
        activity = self._controller.activity
        return None if activity is None else ACTIONS[activity]

    @property
    @override
    def current_humidity(self) -> float | None:
        return self._controller.registers.humidity

    @property
    @override
    def target_humidity(self) -> float | None:
        return self._controller.registers.target_humidity

    @override
    async def async_turn_on(self, **kwargs: Any) -> None:
        await self._async_write_field("power", True)

    @override
    async def async_turn_off(self, **kwargs: Any) -> None:
        await self._async_write_field("power", False)

    @override
    async def async_set_humidity(self, humidity: int) -> None:
        await self._async_write_field("target_humidity", humidity)
