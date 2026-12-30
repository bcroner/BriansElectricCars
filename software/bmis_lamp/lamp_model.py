# SPDX-License-Identifier: AGPL-3.0-or-later
"""Reference behaviour of a BMIS v0.2 lamp module (executable specification).

A lamp module firmware conforms when it behaves like `LampModule` for every
sequence of inputs: command frames (with counter and CRC), the hard-wired SAFE
line, and time. Message layouts are in bmis_lamp.dbc.

Rules (BMIS section 8.2):
  * A command frame is accepted only if its CRC is right and its counter is
    the previous counter + 1 (mod 16); the first frame after power-up sets the
    counter. Rejected frames are ignored, as if not received.
  * The module lights exactly the functions it carries that the last accepted
    command asks for.
  * If no frame is accepted for COMMAND_TIMEOUT_MS, the module enters
    fail-safe: tail / position functions on, and its SAFE-line function (stop
    for a rear module carrying stop, low beam for a headlamp module) follows
    the hard-wired SAFE input. All other functions are off. The base drives
    SAFE from the brake switch and light switch through hardware alone, so
    stop lamps and headlamps keep working if software or the bus fails.
  * Fail-safe ends at the next two consecutive accepted frames.
"""
from __future__ import annotations

COMMAND_TIMEOUT_MS = 200
RECOVERY_FRAMES = 2

# function bits: the same numbering in Request, FunctionsOn and FunctionMask (bmis_lamp.dbc)
LOW_BEAM, HIGH_BEAM, DRL, POSITION, TURN_LEFT, TURN_RIGHT, TAIL, STOP, REVERSE, CHMSL, PLATE, REAR_FOG = (1 << i for i in range(12))
FAILSAFE_STEADY = POSITION | TAIL | PLATE           # lit steadily in fail-safe, if carried
SAFE_LINE_FUNCTIONS = LOW_BEAM | STOP | CHMSL        # follow the SAFE input in fail-safe, if carried


def crc8_j1850(data: bytes) -> int:
    """CRC-8 SAE J1850: polynomial 0x1D, initial 0xFF, final XOR 0xFF."""
    crc = 0xFF
    for b in data:
        crc ^= b
        for _ in range(8):
            crc = ((crc << 1) ^ 0x1D) & 0xFF if crc & 0x80 else (crc << 1) & 0xFF
    return crc ^ 0xFF


def frame_crc(frame: bytes, data_id: int) -> int:
    """CRC over the data ID (the message's CAN ID, 2 bytes), byte 0 and bytes 2..7."""
    return crc8_j1850(data_id.to_bytes(2, "little") + frame[0:1] + frame[2:8])


def make_frame(counter: int, functions: int, data_id: int) -> bytes:
    """A command frame: counter in byte 0, CRC in byte 1, Request (function bits) in bytes 2-3."""
    f = bytearray(8)
    f[0] = counter & 0xF
    f[2:4] = (functions & 0xFFFF).to_bytes(2, "little")
    f[1] = frame_crc(bytes(f), data_id)
    return bytes(f)


class LampModule:
    def __init__(self, carries: int, data_id: int):
        self.carries = carries          # functions this module has light sources for
        self.data_id = data_id          # 0x310 front or 0x320 rear command frame
        self.last_ok_ms: float | None = None
        self.counter: int | None = None
        self.commanded = 0
        self.failsafe = True            # until the first accepted frames
        self.good_run = 0

    def receive(self, frame: bytes, now_ms: float) -> bool:
        if len(frame) != 8 or frame[1] != frame_crc(frame, self.data_id):
            return False
        c = frame[0] & 0xF
        if self.counter is not None and c != (self.counter + 1) & 0xF:
            self.counter = c            # resynchronise, but don't trust this frame
            self.good_run = 0
            return False
        self.counter = c
        self.last_ok_ms = now_ms
        self.commanded = int.from_bytes(frame[2:4], "little")
        self.good_run += 1
        if self.failsafe and self.good_run >= RECOVERY_FRAMES:
            self.failsafe = False
        return True

    def lit(self, now_ms: float, safe_line: bool) -> int:
        """Functions lit at time now_ms."""
        if self.last_ok_ms is None or now_ms - self.last_ok_ms > COMMAND_TIMEOUT_MS:
            self.failsafe = True
            self.good_run = 0
        if self.failsafe:
            out = self.carries & FAILSAFE_STEADY
            if safe_line:
                out |= self.carries & SAFE_LINE_FUNCTIONS
            return out
        return self.carries & self.commanded
