"""Device library for Honeywell Modbus controllers.

Depends only on ``modbus_connection``, never on Home Assistant, so it can be
tested on its own and lifted into a separate package later.
"""

from .const import (
    Baudrate,
    DisplayPage,
    HumidifierActivity,
    HumidityMode,
    Model,
    Parity,
    PowerOnState,
    PurifierActivity,
    Relay4Mode,
    StandbyMode,
    StartupPage,
    ValueRange,
)
from .controller import Controller
from .h46d1215 import H46D1215
from .h46d1217u import H46D1217U

CONTROLLERS: dict[Model, type[Controller]] = {
    controller.model: controller for controller in (H46D1215, H46D1217U)
}

__all__ = [
    "CONTROLLERS",
    "H46D1215",
    "H46D1217U",
    "Baudrate",
    "Controller",
    "DisplayPage",
    "HumidifierActivity",
    "HumidityMode",
    "Model",
    "Parity",
    "PowerOnState",
    "PurifierActivity",
    "Relay4Mode",
    "StandbyMode",
    "StartupPage",
    "ValueRange",
]
