"""Sensor platform for Honeywell controllers."""

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any, override

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.const import (
    PERCENTAGE,
    EntityCategory,
    UnitOfDataRate,
    UnitOfDensity,
    UnitOfRatio,
    UnitOfTime,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .coordinator import HoneywellConfigEntry
from .device import Model, Parity, PurifierActivity
from .device.const import BAUD_RATES
from .entity import HoneywellEntity, entities_for_model

PARALLEL_UPDATES = 0


@dataclass(frozen=True, kw_only=True)
class HoneywellSensorEntityDescription(SensorEntityDescription):
    """A sensor read off the controller."""

    value_fn: Callable[[Any], float | str | None]


def _register(field: str) -> Callable[[Any], float | None]:
    """Read one register field by name."""
    return lambda controller: getattr(controller.registers, field)


def _filter_hours(key: str) -> HoneywellSensorEntityDescription:
    return HoneywellSensorEntityDescription(
        key=key,
        translation_key=key,
        device_class=SensorDeviceClass.DURATION,
        native_unit_of_measurement=UnitOfTime.HOURS,
        state_class=SensorStateClass.TOTAL_INCREASING,
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=_register(key),
    )


def _baud_rate(controller: Any) -> int | None:
    code = controller.registers.baudrate
    return None if code is None else BAUD_RATES[code]


def _parity(controller: Any) -> str | None:
    parity = controller.registers.parity
    return None if parity is None else parity.name.lower()


# The RS485 settings the controller reports, as set on its panel.
_LINK_SETTINGS = (
    HoneywellSensorEntityDescription(
        key="unit_id",
        translation_key="unit_id",
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=_register("unit_id"),
    ),
    HoneywellSensorEntityDescription(
        key="baudrate",
        translation_key="baudrate",
        device_class=SensorDeviceClass.DATA_RATE,
        native_unit_of_measurement=UnitOfDataRate.BITS_PER_SECOND,
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=_baud_rate,
    ),
    HoneywellSensorEntityDescription(
        key="parity",
        translation_key="parity",
        device_class=SensorDeviceClass.ENUM,
        options=[parity.name.lower() for parity in Parity],
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=_parity,
    ),
)

DESCRIPTIONS = {
    Model.H46D1215: (
        HoneywellSensorEntityDescription(
            key="humidity",
            device_class=SensorDeviceClass.HUMIDITY,
            native_unit_of_measurement=PERCENTAGE,
            state_class=SensorStateClass.MEASUREMENT,
            value_fn=_register("humidity"),
        ),
        _filter_hours("filter_hours"),
        *_LINK_SETTINGS,
    ),
    Model.H46D1217U: (
        HoneywellSensorEntityDescription(
            key="co2",
            device_class=SensorDeviceClass.CO2,
            native_unit_of_measurement=UnitOfRatio.PARTS_PER_MILLION,
            state_class=SensorStateClass.MEASUREMENT,
            value_fn=_register("co2"),
        ),
        HoneywellSensorEntityDescription(
            key="pm25",
            device_class=SensorDeviceClass.PM25,
            native_unit_of_measurement=UnitOfDensity.MICROGRAMS_PER_CUBIC_METER,
            state_class=SensorStateClass.MEASUREMENT,
            value_fn=_register("pm25"),
        ),
        HoneywellSensorEntityDescription(
            key="activity",
            translation_key="purifier_activity",
            device_class=SensorDeviceClass.ENUM,
            options=[activity.value for activity in PurifierActivity],
            value_fn=lambda controller: controller.activity,
        ),
        _filter_hours("co2_filter_hours"),
        _filter_hours("pm25_filter_hours"),
        *_LINK_SETTINGS,
    ),
}


async def async_setup_entry(
    hass: HomeAssistant,
    entry: HoneywellConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the sensors."""
    async_add_entities(
        entities_for_model(entry.runtime_data, DESCRIPTIONS, HoneywellSensor)
    )


class HoneywellSensor(HoneywellEntity, SensorEntity):
    """A controller sensor."""

    entity_description: HoneywellSensorEntityDescription

    @property
    @override
    def native_value(self) -> float | str | None:
        return self.entity_description.value_fn(self.coordinator.controller)
