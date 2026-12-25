# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Whether a memory hangs on the processor side of a Zynq-7000, also where the board gives no pin functions (D-261).

The processor's memory pins are the same on every part in a package. IPC-2581 files and many KiCad footprints name the
balls alone; there the ball of each data net tells.
"""

from __future__ import annotations

import re

from skewgate.board.model import Footprint

# Balls of PS_DDR_DQ0 to DQ31 by number of balls. Read from the pin functions of six boards: CLG400 (2), CLG484 (3, all
# the same) and FFG676 (1).
_DQ = {
    400: "C3 B3 A2 A4 D3 D1 C1 E1 E2 E3 G3 H3 J3 H2 H1 J1 P1 P3 R3 R1 T4 U4 U2 U3 V1 Y3 W1 Y4 Y2 W3 V2 V3",
    484: "D1 C3 B2 D3 E3 E1 F2 F1 G2 G1 L1 L2 L3 K1 J1 K3 M1 T3 N3 T1 R3 T2 M2 R1 AA3 U1 AA1 U2 W1 Y3 W3 Y1",
    676: "J26 F25 J25 G26 H26 H23 J24 J23 K26 L23 M26 K23 M25 N24 M24 N23 R26 P24 N26 P23 T24 T25 T23 R23 V24 U26 U24 "
    "U25 W26 Y25 Y26 W23",
}
_FUNCTION = re.compile(r"PS_|IO_")


def on_processor(fpga: Footprint, data: set[str]) -> bool | None:
    """Whether the data nets reach the processor's memory pins; None when neither functions nor balls tell."""
    pads = [p for p in fpga.pads if p.net in data]
    if any(_FUNCTION.match(p.pin_function or "") for p in fpga.pads):
        return any((p.pin_function or "").startswith("PS_DDR") for p in pads)
    balls = set(_DQ.get(len({p.pin for p in fpga.pads}), "").split())
    if not balls or not pads:
        return None
    return all(p.pin in balls for p in pads)
