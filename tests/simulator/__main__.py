"""Run the simulated RS485 bus: ``python -m tests.simulator``.

Point the integration at it as an "RTU over TCP bridge" (host 127.0.0.1,
port 8899), or run socat to test the serial path:

    socat pty,raw,echo=0,link=/tmp/ttyHONEYWELL tcp:127.0.0.1:8899
"""

import argparse
import asyncio
import logging
import random

from custom_components.honeywell_modbus.device import Model

from .controllers import SIMULATED_CONTROLLERS
from .server import RtuOverTcpServer

DEFAULT_PORT = 8899
DEFAULT_BAUDRATE = 9600
DEFAULT_TICK = 1.0
DEFAULT_TIME_SCALE = 60.0
DEFAULT_UNITS = {Model.H46D1217U: 1, Model.H46D1215: 2}


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=DEFAULT_PORT)
    parser.add_argument(
        "--baudrate",
        type=int,
        default=DEFAULT_BAUDRATE,
        help="pace replies as a bus at this speed would; 0 answers at once",
    )
    for model, unit_id in DEFAULT_UNITS.items():
        parser.add_argument(
            f"--{model.value}-unit",
            type=int,
            default=unit_id,
            help=f"{model.name} unit id; 0 leaves it off the bus",
        )
    parser.add_argument("--tick", type=float, default=DEFAULT_TICK)
    parser.add_argument(
        "--time-scale",
        type=float,
        default=DEFAULT_TIME_SCALE,
        help="simulated seconds per real second (run-time counters)",
    )
    parser.add_argument("--seed", type=int, default=None)
    parser.add_argument("-v", "--verbose", action="store_true")
    return parser.parse_args()


async def _main(args: argparse.Namespace) -> None:
    rng = random.Random(args.seed)
    controllers = {}
    for model, controller_class in SIMULATED_CONTROLLERS.items():
        if unit_id := getattr(args, f"{model.value}_unit"):
            controllers[unit_id] = controller_class(rng)
    bus = RtuOverTcpServer(controllers, args.baudrate or None)
    server = await bus.start(args.host, args.port)
    logging.info(
        "serving %s on %s:%d",
        {unit: type(c).__name__ for unit, c in controllers.items()},
        args.host,
        args.port,
    )
    async with server:
        await asyncio.gather(
            server.serve_forever(), bus.run_physics(args.tick, args.time_scale)
        )


def main() -> None:
    args = _parse_args()
    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.INFO,
        format="%(asctime)s %(levelname)s %(message)s",
    )
    asyncio.run(_main(args))


if __name__ == "__main__":
    main()
