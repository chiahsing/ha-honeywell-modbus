"""Serve simulated controllers as Modbus RTU over a raw TCP socket.

That is what a transparent RS485-to-TCP bridge puts on the network, so the
integration talks to this exactly as it would to the bridge. A unit id no
controller answers to gets no reply, as on a real RS485 bus.
"""

import asyncio
from collections.abc import Mapping
import logging
import struct

from .controllers import SimulatedController
from .rtu import (
    MAX_READ_COUNT,
    ExceptionCode,
    FunctionCode,
    ModbusException,
    Request,
    echo_response,
    exception_response,
    parse_request,
    read_response,
    split_frame,
)

_LOGGER = logging.getLogger(__name__)

BITS_PER_CHARACTER = 10  # start + 8 data + stop
READ_BUFFER_SIZE = 256


def handle(controller: SimulatedController, request: Request) -> bytes:
    """Answer one request addressed to ``controller``."""
    try:
        match request.function_code:
            case (
                FunctionCode.READ_HOLDING_REGISTERS | FunctionCode.READ_INPUT_REGISTERS
            ):
                address, count = struct.unpack(">HH", request.payload)
                if not 1 <= count <= MAX_READ_COUNT:
                    raise ModbusException(ExceptionCode.ILLEGAL_DATA_VALUE)
                values = controller.read(request.function_code, address, count)
                return read_response(request, values)
            case FunctionCode.WRITE_SINGLE_REGISTER:
                address, value = struct.unpack(">HH", request.payload)
                controller.write(address, value)
                return echo_response(request)
            case _:
                # The manuals list FC03/FC04/FC06 only.
                raise ModbusException(ExceptionCode.ILLEGAL_FUNCTION)
    except ModbusException as err:
        _LOGGER.info("unit %d: %s", request.unit_id, err.code.name)
        return exception_response(request, err.code)


class RtuOverTcpServer:
    """One RS485 bus, reachable over TCP."""

    def __init__(
        self,
        controllers: Mapping[int, SimulatedController],
        baudrate: int | None = None,
    ) -> None:
        self.controllers = controllers
        for unit_id, controller in controllers.items():
            controller["unit_id"] = unit_id
        self.clients = 0
        """How many TCP clients are connected now (many bridges allow one)."""
        self._seconds_per_byte = (
            BITS_PER_CHARACTER / baudrate if baudrate is not None else 0.0
        )

    async def start(self, host: str, port: int) -> asyncio.Server:
        return await asyncio.start_server(self._serve, host, port)

    async def _serve(
        self, reader: asyncio.StreamReader, writer: asyncio.StreamWriter
    ) -> None:
        peer = writer.get_extra_info("peername")
        self.clients += 1
        _LOGGER.info("client connected: %s (%d open)", peer, self.clients)
        buffer = b""
        try:
            while chunk := await reader.read(READ_BUFFER_SIZE):
                buffer += chunk
                while (split := split_frame(buffer)) is not None:
                    frame, buffer = split
                    request = parse_request(frame)
                    if request is None:
                        # Lost sync: drop what is buffered and wait for the
                        # client's next request, as the line going quiet would.
                        _LOGGER.warning("dropping frame with bad CRC: %s", frame.hex())
                        buffer = b""
                        continue
                    if (response := self._answer(request)) is not None:
                        await asyncio.sleep(
                            (len(frame) + len(response)) * self._seconds_per_byte
                        )
                        writer.write(response)
                        await writer.drain()
        except ConnectionError:
            pass
        finally:
            self.clients -= 1
            _LOGGER.info("client disconnected: %s", peer)
            writer.close()

    def _answer(self, request: Request) -> bytes | None:
        controller = self.controllers.get(request.unit_id)
        if controller is None:
            return None
        return handle(controller, request)

    async def run_physics(self, interval: float, time_scale: float) -> None:
        """Step every controller forever; ``time_scale`` simulated s per real s."""
        while True:
            await asyncio.sleep(interval)
            for controller in self.controllers.values():
                controller.step(interval * time_scale)
