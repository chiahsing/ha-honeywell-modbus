"""Turn config entry data into Modbus link parameters."""

from collections.abc import Mapping
from typing import Any

from homeassistant.const import CONF_DEVICE, CONF_HOST, CONF_PORT
from modbus_connection import ModbusSerialParams

from .const import (
    CONF_BAUDRATE,
    CONF_CONNECTION_TYPE,
    CONF_PARITY,
    CONF_UNIT_ID,
    DEFAULT_BAUDRATE,
    ConnectionType,
)


def _socket_device(host: str, port: int) -> str:
    """The serial device for a raw TCP tunnel; an IPv6 literal is bracketed."""
    address = f"[{host}]" if ":" in host else host
    return f"socket://{address}:{port}"


def build_params(data: Mapping[str, Any]) -> ModbusSerialParams:
    """Build the link parameters a config entry's data describes."""
    match ConnectionType(data[CONF_CONNECTION_TYPE]):
        case ConnectionType.SERIAL:
            return ModbusSerialParams(
                device=data[CONF_DEVICE],
                baudrate=data[CONF_BAUDRATE],
                parity=data[CONF_PARITY],
            )
        case ConnectionType.RTU_OVER_TCP:
            # RTU frames tunnelled through a raw socket are a serial link to
            # modbus-connection. The bridge owns the real line settings; the
            # baud rate here only paces frames.
            return ModbusSerialParams(
                device=_socket_device(data[CONF_HOST], data[CONF_PORT]),
                baudrate=DEFAULT_BAUDRATE,
            )


def unique_id(data: Mapping[str, Any]) -> str:
    """Identify one controller: the bus it sits on and its unit id."""
    params = build_params(data)
    endpoint = "/".join(str(part) for part in params.endpoint)
    return f"{endpoint}#{data[CONF_UNIT_ID]}"
