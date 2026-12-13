"""Honeywell H46D1215 / H46D1217U controllers over Modbus RTU."""

from homeassistant.components.modbus import async_get_unit
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryError, HomeAssistantError

from .connection import build_params
from .const import CONF_MODEL, CONF_UNIT_ID, DOMAIN
from .coordinator import HoneywellConfigEntry, HoneywellCoordinator
from .device import CONTROLLERS, Model

# Each platform adds only the entities the entry's model has.
PLATFORMS = [
    Platform.BINARY_SENSOR,
    Platform.BUTTON,
    Platform.FAN,
    Platform.HUMIDIFIER,
    Platform.NUMBER,
    Platform.SELECT,
    Platform.SENSOR,
    Platform.SWITCH,
]


async def async_setup_entry(hass: HomeAssistant, entry: HoneywellConfigEntry) -> bool:
    """Set up one controller."""
    try:
        unit = async_get_unit(
            hass, entry, build_params(entry.data), entry.data[CONF_UNIT_ID]
        )
    except HomeAssistantError as err:
        # The bus is already open with different line settings.
        raise ConfigEntryError(
            translation_domain=DOMAIN,
            translation_key="connection_in_use",
            translation_placeholders={"error": str(err)},
        ) from err

    coordinator = HoneywellCoordinator(
        hass, entry, CONTROLLERS[Model(entry.data[CONF_MODEL])](unit)
    )
    await coordinator.async_config_entry_first_refresh()
    entry.runtime_data = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: HoneywellConfigEntry) -> bool:
    """Unload a controller; the shared bus closes behind the last one."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
