# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Strobe and mask of a byte lane from the memory device's pins, where the net names do not tell (D-217).

A lane's data nets end on one byte of a DRAM. The strobe and mask pins of that byte (LDQS, DQSU_t, UDM#/UDBI#; DQS on a
x8 device) carry the nets that belong to the lane, whatever they are called.
"""

from __future__ import annotations

import re
from collections import Counter
from dataclasses import dataclass

from skewgate.board.model import Board, Footprint
from skewgate.constraints.pairs import complement, pair_base

_BALL = re.compile(r"_[A-Z]{1,2}\d{1,2}$")  # pin functions that end with the ball: LDQS_G3
_DATA = re.compile(r"DQ([LU])?(\d+)")
_MASK = re.compile(r"(?:N?([LU])DM|DM([LU])|DM(?![LU]))")
_STROBE = re.compile(r"(?:([LU])DQS|DQS([LU])|DQS)(?:_?[TPCNB]|[#+-])?")


@dataclass(frozen=True)
class Strobe:
    """What the pins say about one lane: the memory, the strobe pair (net names) and the mask net."""

    device: str
    pair: tuple[str, str]  # true, complement
    mask: str | None

    @property
    def base(self) -> str:
        return pair_base(self.pair[0])


def _byte(function: str) -> tuple[str, str] | None:
    """("DQ" | "DQS" | "DM", "L" | "U") of a DRAM pin; a pin without a letter counts to the lower byte."""
    name = re.sub(r"[~{}/\\ ]", "", _BALL.sub("", function.upper().split("/")[0].strip() or function.upper()))
    if m := _DATA.fullmatch(name):
        return "DQ", m[1] or ("L" if int(m[2]) < 8 else "U")
    if m := _STROBE.fullmatch(name):
        return "DQS", m[1] or m[2] or "L"
    if m := _MASK.match(name):
        return "DM", m[1] or m[2] or "L"
    return None


def _on(device: Footprint, kind: str, byte: str) -> set[str]:
    return {p.net for p in device.pads if p.net and p.pin_function and _byte(p.pin_function) == (kind, byte)}


def strobe_of(board: Board, data: set[str], fpga: str) -> Strobe | None:
    """The strobe of the lane with the nets `data`, or None when the pins do not give one pair that reaches `fpga`."""
    for device in sorted(board.footprints, key=lambda f: f.refdes):
        bytes_ = Counter(
            b[1]
            for p in device.pads
            if device.refdes != fpga
            and p.net in data
            and p.pin_function
            and (b := _byte(p.pin_function))
            and b[0] == "DQ"
        )
        if len(bytes_) != 1 or sum(bytes_.values()) < len(data) // 2:
            continue  # not this memory, or nets of two bytes: the names mean something else
        byte = next(iter(bytes_))
        reached = {p.net for f in board.footprints if f.refdes == fpga for p in f.pads}
        nets = _on(device, "DQS", byte) & reached
        pair = next(((n, c) for n in sorted(nets) if (c := complement(n, nets)) in nets and c), None)
        if pair is None or len(nets) != 2:
            continue
        mask = _on(device, "DM", byte) & reached
        return Strobe(device.refdes, pair, next(iter(mask)) if len(mask) == 1 else None)
    return None
