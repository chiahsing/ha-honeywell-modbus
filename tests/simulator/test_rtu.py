"""Tests for the simulator's RTU framing."""

from .rtu import crc16, parse_request, request_size, with_crc

# A textbook frame: read 10 holding registers from unit 1 at 0.
READ_FRAME = bytes.fromhex("01030000000ac5cd")


def test_crc_matches_reference_frame() -> None:
    assert with_crc(READ_FRAME[:-2]) == READ_FRAME
    assert crc16(READ_FRAME) == 0


def test_sizes_requests() -> None:
    assert request_size(b"\x01") is None
    assert request_size(READ_FRAME[:3]) == len(READ_FRAME)
    # FC16 is sized from its byte count.
    assert request_size(bytes.fromhex("011000000002")) is None
    assert request_size(bytes.fromhex("01100000000204")) == 7 + 4 + 2
    # An unknown function code takes everything buffered, to be refused.
    write_coil = bytes.fromhex("01050000ff008c3a")
    assert request_size(write_coil) == len(write_coil)
    request = parse_request(write_coil)
    assert request is not None
    assert (request.unit_id, request.function_code) == (1, 5)


def test_rejects_bad_crc() -> None:
    assert parse_request(READ_FRAME[:-1] + b"\x00") is None
    request = parse_request(READ_FRAME)
    assert request is not None
    assert (request.unit_id, request.function_code) == (1, 3)
