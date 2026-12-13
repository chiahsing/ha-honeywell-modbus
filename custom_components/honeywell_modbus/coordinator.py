"""Poll one Honeywell controller."""

from collections.abc import Awaitable, Callable
import logging
from typing import override

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from modbus_connection import ModbusError

from .const import DOMAIN, SCAN_INTERVAL
from .device import Controller

_LOGGER = logging.getLogger(__name__)

type HoneywellConfigEntry = ConfigEntry[HoneywellCoordinator]


def _read_failed(error: str) -> UpdateFailed:
    """A failed poll, naming what went wrong so the log says why."""
    return UpdateFailed(
        translation_domain=DOMAIN,
        translation_key="communication_error",
        translation_placeholders={"error": error},
    )


class HoneywellCoordinator(DataUpdateCoordinator[None]):
    """Poll a controller; entities read its state straight off the device."""

    config_entry: HoneywellConfigEntry

    def __init__(
        self,
        hass: HomeAssistant,
        entry: HoneywellConfigEntry,
        controller: Controller,
    ) -> None:
        super().__init__(
            hass,
            _LOGGER,
            config_entry=entry,
            name=entry.title,
            update_interval=SCAN_INTERVAL,
        )
        self.controller = controller

    @override
    async def _async_update_data(self) -> None:
        try:
            report = await self.controller.async_update()
        except ModbusError as err:
            raise _read_failed(str(err)) from err
        if not report.complete:
            failures = [*report.failed.values()]
            raise _read_failed(
                "; ".join(str(failure) for failure in failures)
            ) from ExceptionGroup("registers failed to refresh", failures)

    async def async_write(
        self, action: Callable[[Controller], Awaitable[None]]
    ) -> None:
        """Run a write against the controller, then refresh what it changed."""
        try:
            await action(self.controller)
        except ValueError as err:
            # Off a step Home Assistant does not check, such as the filter
            # limit's 100 h, or outside a range the spec sets.
            raise ServiceValidationError(
                translation_domain=DOMAIN,
                translation_key="invalid_value",
                translation_placeholders={"error": str(err)},
            ) from err
        except ModbusError as err:
            raise HomeAssistantError(
                translation_domain=DOMAIN,
                translation_key="write_failed",
                translation_placeholders={"error": str(err)},
            ) from err
        # Not the debounced request: a burst of writes would leave the last
        # one unshown for the whole cooldown.
        await self.async_refresh()
