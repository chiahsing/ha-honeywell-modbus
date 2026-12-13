"""Constants for the Honeywell Modbus integration."""

from datetime import timedelta
from enum import StrEnum

from .device import Model
from .device.const import BAUD_RATES

DOMAIN = "honeywell_modbus"
MANUFACTURER = "Honeywell"
SCAN_INTERVAL = timedelta(seconds=15)

CONF_BAUDRATE = "baudrate"
CONF_CONNECTION_TYPE = "connection_type"
CONF_MODEL = "model"
CONF_PARITY = "parity"
CONF_UNIT_ID = "unit_id"


class ConnectionType(StrEnum):
    """How Home Assistant reaches the RS485 bus."""

    SERIAL = "serial"
    """A local serial port, such as a USB RS485 adapter."""

    RTU_OVER_TCP = "rtu_over_tcp"
    """A transparent TCP-to-RS485 bridge passing RTU frames through."""


BAUDRATES = tuple(BAUD_RATES.values())
DEFAULT_BAUDRATE = 9600
PARITIES = ("N", "E", "O")
DEFAULT_PARITY = "N"
DEFAULT_SERIAL_DEVICE = "/dev/ttyUSB0"
DEFAULT_RTU_OVER_TCP_PORT = 8899
DEFAULT_UNIT_ID = 1
MIN_UNIT_ID = 1
MAX_UNIT_ID = 247
MIN_PORT = 1
MAX_PORT = 65535

MODEL_NAMES = {
    Model.H46D1215: "H46D1215/U",
    Model.H46D1217U: "H46D1217U",
}
