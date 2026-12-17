#!/usr/bin/env python3
"""STC8H1K08 (U13) lighting-MCU serial protocol for the Grand Duchess garland (26LE31027).

Pure Python, standard library only, no serial I/O. It builds and decodes the frames that
travel on the HOST_UART bus between the stock radio module and the lighting MCU, broken
out on header H2 at 115200 baud, 8 data bits, no parity, 1 stop bit.

Frame envelope (every multi-byte field is little-endian)::

    0xAF | dir | cmd | len_lo | len_hi | payload[len] | checksum

``checksum`` is chosen so that the XOR of every byte in the frame, itself included, is 0x00.
``dir`` is 0x01 for a command into U13 and 0x02 for U13's acknowledgement. The one
exception seen on the wire is the timer-clear frame, which the stock radio sends to U13
with ``dir`` 0x02 and an empty payload.

Full write-up: docs/02-STC8H-UART-PROTOCOL.md

Command line::

    python tools/stc8h_protocol.py modes
    python tools/stc8h_protocol.py encode mode twinkle-warm-white --brightness 15
    python tools/stc8h_protocol.py encode off
    python tools/stc8h_protocol.py encode timer-6h
    python tools/stc8h_protocol.py encode timer-clear
    python tools/stc8h_protocol.py decode "af 02 0b 04 00 21 4e 32 01 fe"
"""
from __future__ import annotations

import argparse
from dataclasses import dataclass
import sys

__all__ = [
    "BAUD_RATE",
    "CMD_POWER_OFF",
    "CMD_SET_MODE",
    "CMD_TIMER",
    "DIR_ACK",
    "DIR_COMMAND",
    "Frame",
    "FrameError",
    "MAX_BRIGHTNESS",
    "MIN_BRIGHTNESS",
    "MIN_FRAME_GAP_MS",
    "MODES",
    "MODE_NAMES",
    "SOF",
    "TIMER_6H_MINUTES",
    "build_frame",
    "decode_frame",
    "encode_mode_frame",
    "encode_power_off_frame",
    "encode_timer_6h_frame",
    "encode_timer_clear_frame",
    "expected_ack",
    "format_hex",
    "is_valid_frame",
    "parse_hex",
    "resolve_mode",
    "split_frames",
    "xor_checksum",
]

BAUD_RATE = 115200

SOF = 0xAF
DIR_COMMAND = 0x01
DIR_ACK = 0x02

CMD_POWER_OFF = 0x07
CMD_SET_MODE = 0x0B
CMD_TIMER = 0x0C

MIN_BRIGHTNESS = 1
MAX_BRIGHTNESS = 100

#: The stock button timer: 6 hours on, then 18 hours off, repeating daily.
TIMER_6H_MINUTES = 360

#: Leave at least this long between frames if you do not wait for U13's
#: acknowledgement. The ESPHome config waits for it, and then needs only 15 ms.
MIN_FRAME_GAP_MS = 45

#: Bytes before the payload (SOF, dir, cmd, len_lo, len_hi) plus the checksum.
_OVERHEAD = 6
#: The longest payload seen on the wire is 7 bytes. Anything far beyond that
#: is treated as line noise by the stream splitter.
_MAX_STREAM_PAYLOAD = 32

#: Mode code -> Hubspace cloud value name. The codes are the same numbers the
#: cloud lists for the sister Grand Duchess trees (see doc 03).
MODES: dict[int, str] = {
    20001: "steady-warm-white-mcu",
    20002: "steady-multi-mcu",
    20003: "twinkle-warm-white-mcu",
    20004: "slow-fade-warm-white-mcu",
    20005: "slow-fade-multi-mcu",
    20006: "slow-color-variable-mcu",
    20007: "fast-flip-mcu",
    20008: "slow-flip-mcu",
    20009: "slow-fade-mcu",
    20010: "demo-mcu",
}

#: Mode code -> the effect name used by the ESPHome config and Home Assistant.
MODE_NAMES: dict[int, str] = {
    20001: "Steady Warm White",
    20002: "Steady Multi",
    20003: "Twinkle Warm White",
    20004: "Slow Fade Warm White",
    20005: "Slow Fade Multi",
    20006: "Slow Color Variable",
    20007: "Fast Flip",
    20008: "Slow Flip",
    20009: "Slow Fade",
    20010: "Demo",
}


class FrameError(ValueError):
    """Raised when bytes do not form one well-formed frame."""


def xor_checksum(data: bytes) -> int:
    """Return the XOR of every byte in ``data``.

    Run over a frame without its last byte this gives the checksum to append.
    Run over a complete, intact frame it gives 0x00.
    """
    value = 0
    for byte in data:
        value ^= byte
    return value


def build_frame(direction: int, cmd: int, payload: bytes = b"") -> bytes:
    """Wrap ``payload`` in the 0xAF envelope and append the XOR checksum."""
    for label, value in (("direction", direction), ("cmd", cmd)):
        if not 0 <= value <= 0xFF:
            raise ValueError(f"{label} must fit in one byte, got {value}")
    payload = bytes(payload)
    if len(payload) > 0xFFFF:
        raise ValueError("payload is longer than the 16-bit length field allows")
    body = bytes((SOF, direction, cmd, len(payload) & 0xFF, len(payload) >> 8)) + payload
    return body + bytes((xor_checksum(body),))


def is_valid_frame(frame: bytes) -> bool:
    """True if ``frame`` is exactly one frame with a correct length and checksum."""
    frame = bytes(frame)
    if len(frame) < _OVERHEAD or frame[0] != SOF:
        return False
    if len(frame) != _OVERHEAD + (frame[3] | (frame[4] << 8)):
        return False
    return xor_checksum(frame) == 0


def resolve_mode(mode: int | str) -> int:
    """Turn a mode code, cloud value name or effect name into a mode code.

    Accepts ``20003``, ``"20003"``, ``"0x4E23"``, ``"twinkle-warm-white-mcu"``,
    ``"twinkle-warm-white"`` and ``"Twinkle Warm White"``.
    """
    if isinstance(mode, bool):
        raise ValueError("mode must be a code or a name, not a bool")
    if isinstance(mode, int):
        code = mode
    else:
        text = mode.strip()
        try:
            code = int(text, 0)
        except ValueError:
            slug = text.lower().replace("_", "-").replace(" ", "-")
            if not slug.endswith("-mcu"):
                slug += "-mcu"
            by_slug = {name: number for number, name in MODES.items()}
            if slug not in by_slug:
                raise ValueError(f"unknown mode {mode!r}") from None
            code = by_slug[slug]
    if code not in MODES:
        raise ValueError(f"unknown mode code {code}; valid codes are 20001..20010")
    return code


def encode_mode_frame(mode: int | str, brightness: int = 100, power: bool = True) -> bytes:
    """Cmd 0x0B: set the effect, the brightness (1..100) and the power flag.

    >>> encode_mode_frame(20001, 50).hex(" ")
    'af 01 0b 04 00 21 4e 32 01 fd'
    """
    code = resolve_mode(mode)
    if isinstance(brightness, bool) or not isinstance(brightness, int):
        raise ValueError("brightness must be an integer from 1 to 100")
    if not MIN_BRIGHTNESS <= brightness <= MAX_BRIGHTNESS:
        raise ValueError(f"brightness must be 1..100, got {brightness}")
    payload = bytes((code & 0xFF, code >> 8, brightness, 0x01 if power else 0x00))
    return build_frame(DIR_COMMAND, CMD_SET_MODE, payload)


def encode_power_off_frame() -> bytes:
    """Cmd 0x07: power off. Thirteen bytes, seven zero payload bytes.

    The stock radio follows this frame with the timer-clear frame; see
    :func:`encode_timer_clear_frame`.

    >>> encode_power_off_frame().hex(" ")
    'af 01 07 07 00 00 00 00 00 00 00 00 ae'
    """
    return build_frame(DIR_COMMAND, CMD_POWER_OFF, bytes(7))


def encode_timer_6h_frame() -> bytes:
    """Cmd 0x0C: start the 6 hours on, 18 hours off timer (360 minutes = 0x0168).

    >>> encode_timer_6h_frame().hex(" ")
    'af 01 0c 04 00 01 68 01 00 ce'
    """
    payload = bytes((0x01, TIMER_6H_MINUTES & 0xFF, TIMER_6H_MINUTES >> 8, 0x00))
    return build_frame(DIR_COMMAND, CMD_TIMER, payload)


def encode_timer_clear_frame() -> bytes:
    """Cmd 0x0C with an empty payload: clear the timer.

    This is the one host-to-U13 frame that carries ``dir`` 0x02. It is
    reproduced exactly as the stock radio sends it.

    >>> encode_timer_clear_frame().hex(" ")
    'af 02 0c 00 00 a1'
    """
    return build_frame(DIR_ACK, CMD_TIMER, b"")


def expected_ack(command: bytes) -> bytes:
    """Return the acknowledgement U13 sends for ``command``.

    Known for Cmd 0x0B (an echo with ``dir`` 0x02) and Cmd 0x07 (a fixed
    thirteen-byte frame). No acknowledgement was captured for Cmd 0x0C, so
    asking for one raises :class:`FrameError`.
    """
    frame = decode_frame(command)
    if not frame.valid:
        raise FrameError("command has a bad checksum")
    if frame.direction != DIR_COMMAND:
        raise FrameError("not a host-to-U13 command frame")
    if frame.cmd == CMD_SET_MODE:
        return build_frame(DIR_ACK, CMD_SET_MODE, frame.payload)
    if frame.cmd == CMD_POWER_OFF:
        return build_frame(DIR_ACK, CMD_POWER_OFF, bytes(6) + b"\xaa")
    raise FrameError(f"no acknowledgement is documented for cmd 0x{frame.cmd:02X}")


@dataclass(frozen=True)
class Frame:
    """One decoded frame. ``valid`` is False when the XOR check fails."""

    direction: int
    cmd: int
    payload: bytes
    checksum: int
    valid: bool
    raw: bytes

    @property
    def is_ack(self) -> bool:
        return self.direction == DIR_ACK

    @property
    def _is_mode_frame(self) -> bool:
        return self.cmd == CMD_SET_MODE and len(self.payload) == 4

    @property
    def mode(self) -> int | None:
        """Mode code for a Cmd 0x0B frame, otherwise None."""
        if not self._is_mode_frame:
            return None
        return self.payload[0] | (self.payload[1] << 8)

    @property
    def mode_name(self) -> str | None:
        return MODE_NAMES.get(self.mode) if self.mode is not None else None

    @property
    def brightness(self) -> int | None:
        """Brightness percent for a Cmd 0x0B frame, otherwise None."""
        return self.payload[2] if self._is_mode_frame else None

    @property
    def power(self) -> bool | None:
        """Power flag for a Cmd 0x0B frame, otherwise None."""
        return bool(self.payload[3]) if self._is_mode_frame else None

    @property
    def timer_minutes(self) -> int | None:
        """On-time in minutes for a Cmd 0x0C timer frame, otherwise None."""
        if self.cmd != CMD_TIMER or len(self.payload) != 4:
            return None
        return self.payload[1] | (self.payload[2] << 8)

    def describe(self) -> str:
        """One readable line, for logs and the command line."""
        check = "XOR OK" if self.valid else "XOR BAD"
        who = {DIR_COMMAND: "host -> U13", DIR_ACK: "U13 -> host"}.get(
            self.direction, f"dir 0x{self.direction:02X}"
        )
        if self._is_mode_frame:
            label = self.mode_name or "unknown mode"
            body = (
                f"mode {self.mode} ({label}) at {self.brightness}%, "
                f"power {'ON' if self.power else 'OFF'}"
            )
        elif self.cmd == CMD_POWER_OFF:
            body = "power OFF"
        elif self.cmd == CMD_TIMER and not self.payload:
            body = "timer clear"
            who = "host -> U13"
        elif self.timer_minutes is not None:
            state = "enable" if self.payload[0] else "disable"
            body = f"timer {state}, {self.timer_minutes} minutes on"
        else:
            body = f"cmd 0x{self.cmd:02X}, {len(self.payload)} payload byte(s)"
        return f"{who}: {body} [{check}]"


def decode_frame(data: bytes) -> Frame:
    """Decode exactly one frame.

    Raises :class:`FrameError` if ``data`` is not one whole frame. A frame of
    the right shape with a wrong checksum is returned with ``valid`` False so
    that callers can log it.
    """
    data = bytes(data)
    if len(data) < _OVERHEAD:
        raise FrameError(f"a frame is at least {_OVERHEAD} bytes, got {len(data)}")
    if data[0] != SOF:
        raise FrameError(f"a frame starts with 0xAF, got 0x{data[0]:02X}")
    length = data[3] | (data[4] << 8)
    if len(data) != _OVERHEAD + length:
        raise FrameError(
            f"length field says {_OVERHEAD + length} bytes in total, got {len(data)}"
        )
    return Frame(
        direction=data[1],
        cmd=data[2],
        payload=data[5 : 5 + length],
        checksum=data[-1],
        valid=xor_checksum(data) == 0,
        raw=data,
    )


def split_frames(stream: bytes) -> tuple[list[Frame], bytes]:
    """Pull every complete, checksum-valid frame out of a raw byte stream.

    Returns the frames and the unconsumed tail (a partial frame still
    arriving). Bytes that do not start a valid frame are skipped, which is
    how the ESPHome config resynchronises after line noise.
    """
    stream = bytes(stream)
    frames: list[Frame] = []
    index = 0
    while index < len(stream):
        if stream[index] != SOF:
            index += 1
            continue
        if len(stream) - index < _OVERHEAD:
            break
        length = stream[index + 3] | (stream[index + 4] << 8)
        if length > _MAX_STREAM_PAYLOAD:
            index += 1
            continue
        total = _OVERHEAD + length
        if len(stream) - index < total:
            break
        candidate = stream[index : index + total]
        if xor_checksum(candidate) == 0:
            frames.append(decode_frame(candidate))
            index += total
        else:
            index += 1
    return frames, stream[index:]


def parse_hex(text: str) -> bytes:
    """Parse ``"af 01 0b"``, ``"AF:01:0B"``, ``"0xAF,0x01"`` or ``"af010b"``."""
    cleaned = text.replace("0x", " ").replace("0X", " ")
    for separator in ",:;-_":
        cleaned = cleaned.replace(separator, " ")
    compact = "".join(cleaned.split())
    if len(compact) % 2:
        raise ValueError("hex input has an odd number of digits")
    try:
        return bytes.fromhex(compact)
    except ValueError as err:
        raise ValueError(f"not hex: {text!r}") from err


def format_hex(data: bytes) -> str:
    """Lower-case hex bytes separated by single spaces."""
    return bytes(data).hex(" ")


def _cli(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="stc8h_protocol.py",
        description="Build and decode Grand Duchess garland U13 serial frames. No serial port is opened.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("modes", help="list the ten effect modes")

    encode = sub.add_parser("encode", help="print a frame as hex")
    kinds = encode.add_subparsers(dest="kind", required=True)
    mode = kinds.add_parser("mode", help="Cmd 0x0B: effect, brightness and power")
    mode.add_argument("mode", help="20001..20010, 0x4E21..0x4E2A, or a name such as steady-warm-white")
    mode.add_argument("--brightness", type=int, default=100, help="1..100 (default 100)")
    mode.add_argument("--ack", action="store_true", help="also print the acknowledgement U13 sends")
    off = kinds.add_parser("off", help="Cmd 0x07: power off")
    off.add_argument("--ack", action="store_true", help="also print the acknowledgement U13 sends")
    kinds.add_parser("timer-6h", help="Cmd 0x0C: 6 hours on, 18 hours off")
    kinds.add_parser("timer-clear", help="Cmd 0x0C: clear the timer")

    decode = sub.add_parser("decode", help="decode hex bytes holding one or more frames")
    decode.add_argument("hex", nargs="+", help='for example "af 02 0b 04 00 21 4e 32 01 fe"')

    args = parser.parse_args(argv)

    if args.command == "modes":
        for code, slug in MODES.items():
            print(f"{code}  0x{code:04X}  {code & 0xFF:02x} {code >> 8:02x}  {slug:26s} {MODE_NAMES[code]}")
        return 0

    if args.command == "encode":
        try:
            if args.kind == "mode":
                frame = encode_mode_frame(args.mode, args.brightness)
            elif args.kind == "off":
                frame = encode_power_off_frame()
            elif args.kind == "timer-6h":
                frame = encode_timer_6h_frame()
            else:
                frame = encode_timer_clear_frame()
        except ValueError as err:
            print(f"error: {err}", file=sys.stderr)
            return 2
        print(format_hex(frame))
        if getattr(args, "ack", False):
            print(format_hex(expected_ack(frame)))
        return 0

    try:
        data = parse_hex(" ".join(args.hex))
    except ValueError as err:
        print(f"error: {err}", file=sys.stderr)
        return 2
    frames, tail = split_frames(data)
    for frame in frames:
        print(f"{format_hex(frame.raw)}  {frame.describe()}")
    if tail:
        print(f"{format_hex(tail)}  (not a complete valid frame)")
    return 0 if frames and not tail else 1


if __name__ == "__main__":
    raise SystemExit(_cli())
