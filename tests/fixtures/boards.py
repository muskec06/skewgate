# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Fixture boards with known good and known bad properties (see README.md)."""

from __future__ import annotations

import math
from collections.abc import Callable

from tests.fixtures.builder import BoardBuilder

PITCH = 0.8  # mm between bus nets
BUS_X = 30.0  # mm between driver and receiver pads


def _bus(extra: dict[int, float]) -> BoardBuilder:
    """8 nets DQ0..DQ7 from U1 to U2 on F.Cu; net i gets a bump adding 0.1*i mm (+extra)."""
    b = BoardBuilder(planes=("In1.Cu",))
    for i in range(8):
        net, y = f"DQ{i}", i * PITCH
        b.pad("U1", str(i + 1), net, (0, y)).pad("U2", str(i + 1), net, (BUS_X, y))
        h = 0.05 * i + extra.get(i, 0.0) / 2  # bump height; adds 2*h of length
        sign = 1 if i == 7 else -1 if i == 0 else 1
        teeth = 1 if i in (0, 7) else math.ceil(h / 0.5)  # a higher bump would touch the next net
        if h > 0:
            top = y + sign * h / teeth
            bumps = [p for x in range(10, 10 + 2 * teeth, 2) for p in ((x, y), (x, top), (x + 1, top), (x + 1, y))]
            b.track(net, [(0, y), *bumps, (BUS_X, y)])
        else:
            b.track(net, [(0, y), (BUS_X, y)])
    b.zone("GND", "In1.Cu", [(-2, -8), (BUS_X + 2, -8), (BUS_X + 2, 14), (-2, 14)])
    return b


def bus_matched() -> BoardBuilder:
    """Pad-to-pad lengths 30.0 .. 30.7 mm: spread 0.7 mm, inside a 1 mm match window."""
    return _bus({})


def bus_skewed() -> BoardBuilder:
    """Like bus_matched, but DQ7 has a 10 mm detour (40.7 mm)."""
    return _bus({7: 10.0})


def plane_split() -> BoardBuilder:
    """CLK on F.Cu crosses a 1 mm gap (x 14.5..15.5) between two GND zones on In1.Cu."""
    b = BoardBuilder(planes=("In1.Cu",))
    b.pad("U1", "1", "CLK", (0, 0)).pad("U2", "1", "CLK", (30, 0))
    b.track("CLK", [(0, 0), (30, 0)])
    b.pad("U1", "2", "CTRL", (0, 4)).pad("U2", "2", "CTRL", (30, 4))
    b.track("CTRL", [(0, 4), (14, 4), (14, 8)])  # stays over the left zone
    b.track("CTRL", [(14, 8), (14, 9)])
    b.via("CTRL", (14, 9))
    b.track("CTRL", [(14, 9), (30, 9), (30, 5)], layer="B.Cu")  # B.Cu refers to In2.Cu
    b.via("CTRL", (30, 5))
    b.track("CTRL", [(30, 5), (30, 4)])
    b.zone("GND", "In1.Cu", [(-2, -5), (14.5, -5), (14.5, 12), (-2, 12)], name="GND left")
    b.zone("GND", "In1.Cu", [(15.5, -5), (32, -5), (32, 12), (15.5, 12)], name="GND right")
    b.zone("GND", "In2.Cu", [(-2, -5), (32, -5), (32, 12), (-2, 12)], name="GND solid")
    return b


def open_net() -> BoardBuilder:
    """RST joins U1.1, R1.1 and C1.1, but only U1.1 to R1.1 is routed: C1.1 is open."""
    b = BoardBuilder()
    b.pad("U1", "1", "RST", (0, 0)).pad("R1", "1", "RST", (10, 0)).pad("C1", "1", "RST", (10, 5))
    b.track("RST", [(0, 0), (10, 0)])
    b.pad("R1", "2", "VCC", (11, 0)).pad("C1", "2", "GND", (11, 5))
    b.pad("U1", "2", "VCC", (0, 2))
    b.track("VCC", [(0, 2), (11, 2), (11, 0)])  # VCC is complete
    return b


def tight_parallel() -> BoardBuilder:
    """A/B run 10 mm with a 0.1 mm edge gap (0.2 mm pitch, 0.1 mm width); C/D with 0.5 mm gap."""
    b = BoardBuilder()
    for net, y in (("A", 0.0), ("B", 0.2), ("C", 3.0), ("D", 3.6)):
        b.pad("U1", net, net, (0, y), size=(0.1, 0.1)).pad("U2", net, net, (10, y), size=(0.1, 0.1))
        b.track(net, [(0, y), (10, y)], width=0.1)
    return b


def via_stub() -> BoardBuilder:
    """6 layers. HS uses a through via only from F.Cu to In1.Cu: 2.14 mm stub to B.Cu.
    LS makes the same layer change with a blind F.Cu-In1.Cu via: no stub."""
    b = BoardBuilder(copper=6, planes=("In2.Cu",))
    for net, y, span in (("HS", 0.0, ("F.Cu", "B.Cu")), ("LS", 3.0, ("F.Cu", "In1.Cu"))):
        b.pad("U1", net, net, (0, y)).pad("U2", net, net, (20, y))
        b.track(net, [(0, y), (5, y)]).via(net, (5, y), span=span)
        b.track(net, [(5, y), (15, y)], layer="In1.Cu").via(net, (15, y), span=("F.Cu", "In1.Cu"))
        b.track(net, [(15, y), (20, y)])
    return b


def decoupling() -> BoardBuilder:
    """VCC at y=0 and GND at y=2 joined by zone strips. U1 has C1/C2 (100nF) close and C5
    (10uF, other value); U2 has C3 close and C4 15 mm away: one short and one too far."""
    b = BoardBuilder()
    b.zone("VCC", "F.Cu", [(-5, -0.5), (50, -0.5), (50, 0.5), (-5, 0.5)])
    b.zone("GND", "F.Cu", [(-5, 1.5), (50, 1.5), (50, 2.5), (-5, 2.5)])
    for ref, x in (("U1", 0.0), ("U2", 30.0)):
        b.pad(ref, "1", "VCC", (x, 0)).pad(ref, "2", "GND", (x, 2))
    for ref, x, value in (
        ("C1", 2, "100nF"),
        ("C2", -2, "100n"),
        ("C5", 3.5, "10uF"),
        ("C3", 32, "0.1uF"),
        ("C4", 45, "100nF"),
    ):
        b.pad(ref, "1", "VCC", (x, 0)).pad(ref, "2", "GND", (x, 2)).value(ref, value)
    return b


def fpga_pins() -> BoardBuilder:
    """FPGA U1 against constraints/fpga.xdc: DQ0/DQ1 swapped on A1/A2, LED (LVCMOS33) in a
    1.8 V bank, CLK on a regular pin; CLK2 on an MRCC pin is fine."""
    b = BoardBuilder()
    pins = [
        ("A1", "DQ1", "IO_L1P_T0_14", (0, 0)),
        ("A2", "DQ0", "IO_L1N_T0_14", (1, 0)),
        ("B1", "LED", "IO_L2P_T0_15", (0, 1)),
        ("C1", "CLK", "IO_L3P_T0_15", (0, 2)),
        ("C2", "CLK2", "IO_L12P_T1_MRCC_15", (1, 2)),
        ("V1", "+1V5", "VCCO_14", (2, 0)),
        ("V2", "+1V8", "VCCO_15", (2, 1)),
        ("G1", "GND", "GND", (2, 2)),
    ]
    for pin, net, function, at in pins:
        b.pad("U1", pin, net, at, size=(0.4, 0.4), function=function)
    return b


FIXTURES: dict[str, Callable[[], BoardBuilder]] = {
    "bus_matched": bus_matched,
    "bus_skewed": bus_skewed,
    "plane_split": plane_split,
    "open_net": open_net,
    "tight_parallel": tight_parallel,
    "via_stub": via_stub,
    "decoupling": decoupling,
    "fpga_pins": fpga_pins,
}
