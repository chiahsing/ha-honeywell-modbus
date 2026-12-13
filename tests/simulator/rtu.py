"""Modbus RTU framing: CRC, request parsing and response building."""

from dataclasses import dataclass
from enum import IntEnum
import struct

CRC_SIZE = 2
HEADER_SIZE = 2  # unit id, function code
FIXED_REQUEST_SIZE = 8  # unit, fc, address(2), count-or-value(2), crc(2)
WRITE_MULTIPLE_HEADER_SIZE = 7  # unit, fc, address(2), count(2), byte count
MAX_READ_COUNT = 125
EXCEPTION_FLAG = 0x80

_CRC_POLYNOMIAL = 0xA001
_CRC_INITIAL = 0xFFFF


class FunctionCode(IntEnum):
    READ_HOLDING_REGISTERS = 0x03
    READ_INPUT_REGISTERS = 0x04
    WRITE_SINGLE_REGISTER = 0x06
    WRITE_MULTIPLE_REGISTERS = 0x10


class ExceptionCode(IntEnum):
    ILLEGAL_FUNCTION = 0x01
    ILLEGAL_DATA_ADDRESS = 0x02
    ILLEGAL_DATA_VALUE = 0x03


class ModbusException(Exception):
    """Raised by a simulated device to answer with an exception response."""

    def __init__(self, code: ExceptionCode) -> None:
        super().__init__(code.name)
        self.code = code


def crc16(data: bytes) -> int:
    """CRC-16/MODBUS."""
    crc = _CRC_INITIAL
    for byte in data:
        crc ^= byte
        for _ in range(8):
            crc = (crc >> 1) ^ _CRC_POLYNOMIAL if crc & 1 else crc >> 1
    return crc


def with_crc(body: bytes) -> bytes:
    """Append the CRC, low byte first as RTU sends it."""
    return body + struct.pack("<H", crc16(body))


@dataclass(frozen=True)
class Request:
    unit_id: int
    function_code: int
    payload: bytes
    """Everything between the function code and the CRC."""


def request_size(buffer: bytes) -> int | None:
    """How long the request at the head of ``buffer`` is, once that is known.

    Returns ``None`` while too few bytes have arrived to tell. A function code
    this parser cannot size takes everything buffered: a client sends one
    request and waits, so that is the whole frame, to be refused with an
    illegal-function exception.
    """
    if len(buffer) < HEADER_SIZE:
        return None
    function_code = buffer[1]
    if function_code == FunctionCode.WRITE_MULTIPLE_REGISTERS:
        if len(buffer) < WRITE_MULTIPLE_HEADER_SIZE:
            return None
        return (
            WRITE_MULTIPLE_HEADER_SIZE
            + buffer[WRITE_MULTIPLE_HEADER_SIZE - 1]
            + CRC_SIZE
        )
    if function_code in FunctionCode:
        return FIXED_REQUEST_SIZE
    return len(buffer)


def split_frame(buffer: bytes) -> tuple[bytes, bytes] | None:
    """Split the first whole request off ``buffer``; ``None`` until it arrives."""
    size = request_size(buffer)
    if size is None or len(buffer) < size:
        return None
    return buffer[:size], buffer[size:]


def parse_request(frame: bytes) -> Request | None:
    """Decode one sized frame; ``None`` if its CRC is wrong.

    A function code the simulator does not know is returned without its
    payload, only to be refused.
    """
    if frame[1] not in FunctionCode:
        return Request(frame[0], frame[1], b"")
    body, crc = frame[:-CRC_SIZE], frame[-CRC_SIZE:]
    if struct.unpack("<H", crc)[0] != crc16(body):
        return None
    return Request(body[0], body[1], body[HEADER_SIZE:])


def exception_response(request: Request, code: ExceptionCode) -> bytes:
    return with_crc(
        bytes((request.unit_id, request.function_code | EXCEPTION_FLAG, code))
    )


def read_response(request: Request, values: list[int]) -> bytes:
    data = struct.pack(f">{len(values)}H", *values)
    return with_crc(bytes((request.unit_id, request.function_code, len(data))) + data)


def echo_response(request: Request) -> bytes:
    """FC06 answers with the request itself."""
    return with_crc(bytes((request.unit_id, request.function_code)) + request.payload)
