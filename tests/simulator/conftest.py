"""Run the simulated bus on an ephemeral local port."""

from collections.abc import AsyncIterator
import random
import socket

import pytest

from custom_components.honeywell_modbus.device import Model

from ..snapshots import DEHUMIDIFIER_UNIT_ID, PURIFIER_UNIT_ID
from .controllers import SIMULATED_CONTROLLERS
from .server import RtuOverTcpServer

LOCALHOST = "127.0.0.1"
SEED = 1215


@pytest.fixture
def bus() -> RtuOverTcpServer:
    rng = random.Random(SEED)
    return RtuOverTcpServer(
        {
            PURIFIER_UNIT_ID: SIMULATED_CONTROLLERS[Model.H46D1217U](rng),
            DEHUMIDIFIER_UNIT_ID: SIMULATED_CONTROLLERS[Model.H46D1215](rng),
        }
    )


@pytest.fixture
async def bus_port(socket_enabled: None, bus: RtuOverTcpServer) -> AsyncIterator[int]:
    server = await bus.start(LOCALHOST, 0)
    sock: socket.socket = server.sockets[0]
    yield sock.getsockname()[1]
    server.close()
    await server.wait_closed()
