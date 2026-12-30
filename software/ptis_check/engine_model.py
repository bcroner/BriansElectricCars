# SPDX-License-Identifier: AGPL-3.0-or-later
"""Reference behaviour of a PTIS v0.1 engine controller at the control interface.

An executable specification of how the controller must treat commands, not
engine-control software. Message layouts are in ptis_powertrain.dbc.

  * A command counts only if its CRC is right and its counter is the previous
    one + 1 (mod 16). The first frame after power-up sets the counter. A frame
    with a good CRC and a wrong counter is ignored but resynchronises it.
  * No valid command for 50 ms while running: the torque request becomes zero.
    Two valid commands in a row restore normal running.
  * None for 250 ms: fuel cut and Fault. Leaving Fault takes an Off command.
  * ENABLE wire released: fuel cut at once, whatever the bus says. The engine
    doesn't restart by itself when the wire returns.
  * Torque is limited to what the engine has available.
"""
from __future__ import annotations

import struct

COMMAND_ID = 0x0A0
ZERO_TORQUE_MS, FUEL_CUT_MS = 50, 250
OFF, START, RUN, FUEL_CUT = range(4)                               # command modes
S_OFF, S_STARTING, S_RUNNING, S_ZERO_TORQUE, S_FAULT = range(5)    # controller states


def crc8_j1850(data: bytes) -> int:
    crc = 0xFF
    for b in data:
        crc ^= b
        for _ in range(8):
            crc = ((crc << 1) ^ 0x1D) & 0xFF if crc & 0x80 else (crc << 1) & 0xFF
    return crc ^ 0xFF


def command_frame(counter: int, mode: int, torque_nm: float = 0.0, speed_rpm: float = 0.0, cat_heat: bool = False) -> bytes:
    body = struct.pack("<BhHBB", (counter & 15) | (mode & 7) << 4, round(torque_nm * 10),
                       round(speed_rpm * 4), int(cat_heat), 0)
    return body + bytes([crc8_j1850(struct.pack(">H", COMMAND_ID) + body)])


class EngineController:
    def __init__(self, torque_available_nm: float):
        self.available = torque_available_nm
        self.state = S_OFF
        self.enable = False
        self.request = 0.0
        self.now = 0
        self.last_valid = None
        self.counter = None
        self.good_in_a_row = 0

    @property
    def fuel_on(self) -> bool:
        return self.enable and self.state in (S_STARTING, S_RUNNING, S_ZERO_TORQUE)

    @property
    def torque(self) -> float:
        """Torque the controller may produce now (Nm)."""
        return min(self.request, self.available) if self.fuel_on and self.state == S_RUNNING else 0.0

    def set_enable(self, on: bool) -> None:
        if not on and self.state != S_FAULT:
            self.state, self.request = S_OFF, 0.0
        self.enable = on

    def advance(self, ms: int) -> None:
        self.now += ms
        if self.last_valid is None or self.state in (S_OFF, S_FAULT):
            return
        age = self.now - self.last_valid
        if age >= FUEL_CUT_MS:
            self.state, self.request, self.good_in_a_row = S_FAULT, 0.0, 0
        elif age >= ZERO_TORQUE_MS:
            self.request, self.good_in_a_row = 0.0, 0
            if self.state == S_RUNNING:
                self.state = S_ZERO_TORQUE

    def receive(self, frame: bytes) -> bool:
        """Process one command frame; True if it was accepted."""
        if len(frame) != 8 or crc8_j1850(struct.pack(">H", COMMAND_ID) + frame[:7]) != frame[7]:
            self.good_in_a_row = 0
            return False
        head, torque = struct.unpack_from("<Bh", frame)
        n, mode = head & 15, head >> 4 & 7
        expected = self.counter is None or n == (self.counter + 1) % 16
        self.counter = n
        if not expected:
            self.good_in_a_row = 0
            return False
        self.last_valid = self.now
        self.good_in_a_row += 1
        self._apply(mode, torque / 10)
        return True

    def _apply(self, mode: int, torque: float) -> None:
        if mode in (OFF, FUEL_CUT) or mode > FUEL_CUT:
            self.request = 0.0
            if self.state != S_FAULT or mode == OFF:
                self.state = S_OFF
        elif self.state == S_FAULT or not self.enable:
            self.request = 0.0
        elif mode == START:
            if self.state == S_OFF:
                self.state = S_STARTING
        elif self.state == S_STARTING or self.state == S_RUNNING:
            self.state, self.request = S_RUNNING, torque
        elif self.state == S_ZERO_TORQUE and self.good_in_a_row >= 2:
            self.state, self.request = S_RUNNING, torque
