"""Number platform for Honeywell controllers."""

from dataclasses import dataclass
from typing import override

from homeassistant.components.number import (
    NumberDeviceClass,
    NumberEntity,
    NumberEntityDescription,
    NumberMode,
)
from homeassistant.const import (
    PERCENTAGE,
    EntityCategory,
    UnitOfDensity,
    UnitOfRatio,
    UnitOfTime,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .coordinator import HoneywellConfigEntry
from .device import Model, ValueRange
from .device.const import (
    AUTO_OFF_HOURS,
    BACKLIGHT_MINUTES,
    CO2_ALARM,
    CO2_HYSTERESIS,
    CO2_OFFSET,
    CO2_SETPOINT,
    FILTER_ALARM_HOURS,
    FILTER_HOURS_UNIT,
    FILTER_LIMIT_UNITS,
    HUMIDITY_HYSTERESIS,
    HUMIDITY_OFFSET,
    PM25_ALARM,
    PM25_HYSTERESIS,
    PM25_OFFSET,
    PM25_SETPOINT,
)
from .entity import HoneywellEntity, entities_for_model

PARALLEL_UPDATES = 1


@dataclass(frozen=True, kw_only=True)
class HoneywellNumberEntityDescription(NumberEntityDescription):
    """A writable register; the key names the register field.

    The register holds ``value_range`` in steps of ``scale`` native units.
    """

    value_range: ValueRange
    scale: int = 1


def _setting(
    key: str,
    value_range: ValueRange,
    unit: str,
    device_class: NumberDeviceClass | None = None,
    scale: int = 1,
) -> HoneywellNumberEntityDescription:
    """A configuration value typed into a box."""
    return HoneywellNumberEntityDescription(
        key=key,
        translation_key=key,
        device_class=device_class,
        native_unit_of_measurement=unit,
        entity_category=EntityCategory.CONFIG,
        mode=NumberMode.BOX,
        value_range=value_range,
        scale=scale,
    )


_AUTO_OFF = _setting(
    "auto_off_hours", AUTO_OFF_HOURS, UnitOfTime.HOURS, NumberDeviceClass.DURATION
)

DESCRIPTIONS = {
    Model.H46D1215: (
        _AUTO_OFF,
        _setting("humidity_offset", HUMIDITY_OFFSET, PERCENTAGE),
        _setting("hysteresis", HUMIDITY_HYSTERESIS, PERCENTAGE),
        _setting(
            "filter_hours_limit",
            FILTER_LIMIT_UNITS,
            UnitOfTime.HOURS,
            NumberDeviceClass.DURATION,
            scale=FILTER_HOURS_UNIT,
        ),
    ),
    Model.H46D1217U: (
        HoneywellNumberEntityDescription(
            key="pm25_setpoint",
            translation_key="pm25_setpoint",
            device_class=NumberDeviceClass.PM25,
            native_unit_of_measurement=UnitOfDensity.MICROGRAMS_PER_CUBIC_METER,
            value_range=PM25_SETPOINT,
        ),
        HoneywellNumberEntityDescription(
            key="co2_setpoint",
            translation_key="co2_setpoint",
            device_class=NumberDeviceClass.CO2,
            native_unit_of_measurement=UnitOfRatio.PARTS_PER_MILLION,
            mode=NumberMode.BOX,
            value_range=CO2_SETPOINT,
        ),
        _AUTO_OFF,
        _setting("co2_offset", CO2_OFFSET, UnitOfRatio.PARTS_PER_MILLION),
        _setting("co2_hysteresis", CO2_HYSTERESIS, UnitOfRatio.PARTS_PER_MILLION),
        _setting(
            "co2_alarm",
            CO2_ALARM,
            UnitOfRatio.PARTS_PER_MILLION,
            NumberDeviceClass.CO2,
        ),
        _setting("pm25_offset", PM25_OFFSET, UnitOfDensity.MICROGRAMS_PER_CUBIC_METER),
        _setting(
            "pm25_hysteresis",
            PM25_HYSTERESIS,
            UnitOfDensity.MICROGRAMS_PER_CUBIC_METER,
        ),
        _setting(
            "pm25_alarm",
            PM25_ALARM,
            UnitOfDensity.MICROGRAMS_PER_CUBIC_METER,
            NumberDeviceClass.PM25,
        ),
        _setting(
            "backlight_minutes",
            BACKLIGHT_MINUTES,
            UnitOfTime.MINUTES,
            NumberDeviceClass.DURATION,
        ),
        _setting(
            "co2_filter_alarm_hours",
            FILTER_ALARM_HOURS,
            UnitOfTime.HOURS,
            NumberDeviceClass.DURATION,
        ),
        _setting(
            "pm25_filter_alarm_hours",
            FILTER_ALARM_HOURS,
            UnitOfTime.HOURS,
            NumberDeviceClass.DURATION,
        ),
    ),
}


async def async_setup_entry(
    hass: HomeAssistant,
    entry: HoneywellConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the numbers."""
    async_add_entities(
        entities_for_model(entry.runtime_data, DESCRIPTIONS, HoneywellNumber)
    )


class HoneywellNumber(HoneywellEntity, NumberEntity):
    """A set point or setting held in one register."""

    entity_description: HoneywellNumberEntityDescription

    @property
    @override
    def native_min_value(self) -> float:
        description = self.entity_description
        return description.value_range.minimum * description.scale

    @property
    @override
    def native_max_value(self) -> float:
        description = self.entity_description
        return description.value_range.maximum * description.scale

    @property
    @override
    def native_step(self) -> float:
        description = self.entity_description
        return description.value_range.step * description.scale

    @property
    @override
    def native_value(self) -> float | None:
        return getattr(
            self.coordinator.controller.registers, self.entity_description.key
        )

    @override
    async def async_set_native_value(self, value: float) -> None:
        await self._async_write_field(self.entity_description.key, value)
