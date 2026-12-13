"""Config flow for Honeywell Modbus controllers.

Adding a controller: pick how to reach the RS485 bus, fill in that link, then
pick the model and unit id. Reconfiguring swaps only the link, so a controller
can move from a local serial port to a network bridge and keep its entities.
"""

from collections.abc import Mapping
from typing import Any

from homeassistant.components.modbus import async_get_temporary_unit
from homeassistant.config_entries import (
    SOURCE_RECONFIGURE,
    ConfigFlow,
    ConfigFlowResult,
)
from homeassistant.const import CONF_DEVICE, CONF_HOST, CONF_PORT
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.selector import (
    NumberSelector,
    NumberSelectorConfig,
    NumberSelectorMode,
    SelectSelector,
    SelectSelectorConfig,
    SelectSelectorMode,
    TextSelector,
)
from modbus_connection import ModbusError
import voluptuous as vol

from .connection import build_params, unique_id
from .const import (
    BAUDRATES,
    CONF_BAUDRATE,
    CONF_CONNECTION_TYPE,
    CONF_MODEL,
    CONF_PARITY,
    CONF_UNIT_ID,
    DEFAULT_BAUDRATE,
    DEFAULT_PARITY,
    DEFAULT_RTU_OVER_TCP_PORT,
    DEFAULT_SERIAL_DEVICE,
    DEFAULT_UNIT_ID,
    DOMAIN,
    MAX_PORT,
    MAX_UNIT_ID,
    MIN_PORT,
    MIN_UNIT_ID,
    MODEL_NAMES,
    PARITIES,
    ConnectionType,
)
from .device import CONTROLLERS, Model


def _int_box(minimum: int, maximum: int) -> vol.All:
    return vol.All(
        NumberSelector(
            NumberSelectorConfig(mode=NumberSelectorMode.BOX, min=minimum, max=maximum)
        ),
        vol.Coerce(int),
    )


def _dropdown(options: list[str], **config: Any) -> SelectSelector:
    return SelectSelector(
        SelectSelectorConfig(
            options=options, mode=SelectSelectorMode.DROPDOWN, **config
        )
    )


CONNECTION_SCHEMAS = {
    ConnectionType.SERIAL: vol.Schema(
        {
            vol.Required(CONF_DEVICE, default=DEFAULT_SERIAL_DEVICE): TextSelector(),
            vol.Required(CONF_BAUDRATE, default=str(DEFAULT_BAUDRATE)): vol.All(
                _dropdown([str(rate) for rate in BAUDRATES]), vol.Coerce(int)
            ),
            vol.Required(CONF_PARITY, default=DEFAULT_PARITY): _dropdown(
                list(PARITIES), translation_key=CONF_PARITY
            ),
        }
    ),
    ConnectionType.RTU_OVER_TCP: vol.Schema(
        {
            vol.Required(CONF_HOST): TextSelector(),
            vol.Required(CONF_PORT, default=DEFAULT_RTU_OVER_TCP_PORT): _int_box(
                MIN_PORT, MAX_PORT
            ),
        }
    ),
}

DEVICE_SCHEMA = vol.Schema(
    {
        vol.Required(CONF_MODEL): _dropdown(
            [model.value for model in Model], translation_key=CONF_MODEL
        ),
        vol.Required(CONF_UNIT_ID, default=DEFAULT_UNIT_ID): _int_box(
            MIN_UNIT_ID, MAX_UNIT_ID
        ),
    }
)

_DEVICE_KEYS = (CONF_MODEL, CONF_UNIT_ID)


async def _async_validate(hass: HomeAssistant, data: Mapping[str, Any]) -> str | None:
    """Read the controller once; return an error key, or None if it answered."""
    controller_class = CONTROLLERS[Model(data[CONF_MODEL])]
    try:
        async with async_get_temporary_unit(
            hass, build_params(data), data[CONF_UNIT_ID]
        ) as unit:
            report = await controller_class(unit).async_update()
    except ModbusError:
        return "cannot_connect"
    except HomeAssistantError:
        return "connection_in_use"
    return None if report.complete else "cannot_connect"


class HoneywellConfigFlow(ConfigFlow, domain=DOMAIN):
    """Add or reconfigure one controller."""

    VERSION = 1

    def __init__(self) -> None:
        self._connection: dict[str, Any] = {}

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Pick how to reach the bus."""
        return self.async_show_menu(
            step_id="user", menu_options=[ct.value for ct in ConnectionType]
        )

    async def async_step_reconfigure(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Pick a new way to reach the bus."""
        return self.async_show_menu(
            step_id="reconfigure", menu_options=[ct.value for ct in ConnectionType]
        )

    async def async_step_serial(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """A local serial port."""
        return await self._async_step_connection(ConnectionType.SERIAL, user_input)

    async def async_step_rtu_over_tcp(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """A transparent RS485-to-TCP bridge."""
        return await self._async_step_connection(
            ConnectionType.RTU_OVER_TCP, user_input
        )

    async def _async_step_connection(
        self, connection_type: ConnectionType, user_input: dict[str, Any] | None
    ) -> ConfigFlowResult:
        """Collect one kind of link; a new controller then picks its model."""
        schema = CONNECTION_SCHEMAS[connection_type]
        errors: dict[str, str] = {}
        if user_input is not None:
            self._connection = {CONF_CONNECTION_TYPE: connection_type, **user_input}
            if self.source != SOURCE_RECONFIGURE:
                return await self.async_step_device()
            entry = self._get_reconfigure_entry()
            data = {
                **self._connection,
                **{key: entry.data[key] for key in _DEVICE_KEYS},
            }
            new_unique_id = unique_id(data)
            other = self.hass.config_entries.async_entry_for_domain_unique_id(
                DOMAIN, new_unique_id
            )
            if other is not None and other.entry_id != entry.entry_id:
                return self.async_abort(reason="already_configured")
            if (error := await _async_validate(self.hass, data)) is None:
                return self.async_update_reload_and_abort(
                    entry, unique_id=new_unique_id, data=data
                )
            errors["base"] = error
        elif self.source == SOURCE_RECONFIGURE:
            user_input = dict(self._get_reconfigure_entry().data)
        return self.async_show_form(
            step_id=connection_type.value,
            data_schema=self.add_suggested_values_to_schema(schema, user_input),
            errors=errors,
        )

    async def async_step_device(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Pick the model and unit id, and check the controller answers."""
        errors: dict[str, str] = {}
        if user_input is not None:
            data = {**self._connection, **user_input}
            await self.async_set_unique_id(unique_id(data))
            self._abort_if_unique_id_configured()
            if (error := await _async_validate(self.hass, data)) is None:
                return self.async_create_entry(
                    title=MODEL_NAMES[Model(data[CONF_MODEL])], data=data
                )
            errors["base"] = error
        return self.async_show_form(
            step_id="device",
            data_schema=self.add_suggested_values_to_schema(DEVICE_SCHEMA, user_input),
            errors=errors,
        )
