#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Write boards/flyby-fixture/: a synthetic 4-layer board with an on-board DDR3 fly-by bus (D-133).

Own work, generated here; not a real design. U1 (FPGA, x = 0) drives four DRAMs U2-U5
(x = 20, 35, 50, 65), one byte lane each:
- address/command (DDR3_A0-A9, BA0-2, RAS, CAS, WE, CS0, CKE0, ODT0) and the CK pair
  (DDR3_CK_P/N) run as a fly-by trunk on F.Cu (y = 0.5 mm pitch) from U1 past every DRAM to the
  termination RN1 at x = 80; at each DRAM a via drops to a B.Cu stub up to the DRAM pad at
  y = STUB_TOP (stub length = STUB_TOP - trunk y);
- each lane (DQ8d..8d+7, DM d, DQS d pair) runs point to point on B.Cu from a via next to U1 to
  DRAM U(d+2), one net per row at y < 0; a lane's DRAM pads share one x (LANE_X past the DRAM),
  so the nets of a lane have equal length.
Stackup: F sig / In1 GND / In2 GND / B sig, 0.2 mm dielectrics (eps_r 4.3), 35 um copper.

Seeded faults (everything else is meant to be regular):
1. U4's stub of DDR3_A2 runs LONG_STUB mm further (a pad far from the trunk);
2. every net of lane 3 (U5; the 11 bottom rows) dips DQS_EXTRA[1] / 2 mm down and back on B.Cu,
   each lower row outside the one above: the lane stays matched, but its CK-to-DQS offset is
   DQS_EXTRA[1] mm out of line with lanes 0-2.

Usage: python3 scripts/make_flyby_fixture.py [--check]   (--check: exit 1 if a file differs)
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from tests.fixtures.builder import BoardBuilder  # noqa: E402

DIR = ROOT / "boards" / "flyby-fixture"
PCB = DIR / "flyby-fixture.kicad_pcb"
PRO = DIR / "flyby-fixture.kicad_pro"
W = 0.1  # track width, mm
TRUNK_PITCH = 0.5
ROW_PITCH = 0.5  # lane rows on B.Cu
VIA_STEP = 0.6  # x step of the stub vias at one DRAM
DRAMS = {"U2": 20.0, "U3": 35.0, "U4": 50.0, "U5": 65.0}
TERM_X = 80.0
ADDR = [f"A{i}" for i in range(10)] + ["BA0", "BA1", "BA2", "RAS", "CAS", "WE", "CS0", "CKE0", "ODT0"]
TRUNK = [f"DDR3_{n}" for n in ADDR] + ["DDR3_CK_P", "DDR3_CK_N"]
STUB_TOP = TRUNK_PITCH * len(TRUNK) + 1.0
LONG_STUB = ("U4", "DDR3_A2", 8.0)  # seeded fault 1: refdes, net, extra stub length (mm)
DQS_EXTRA = (3, 12.0)  # seeded fault 2: lane, extra length of every net of the lane (mm)
LANE_X = 7.0  # lane pads sit this far past the DRAM's x
VIA = {"size": 0.3, "drill": 0.15}


def lane_nets(d: int) -> list[str]:
    return [f"DDR3_DQ{8 * d + i}" for i in range(8)] + [f"DDR3_DM{d}", f"DDR3_DQS{d}_P", f"DDR3_DQS{d}_N"]


def _dip(y: float, x0: float, x1: float, depth: float) -> list[tuple[float, float]]:
    """Inner points of a U-shaped dip from (x0, y) to (x1, y), `depth` mm down: +2 * depth mm."""
    return [(x0, y), (x0, y - depth), (x1, y - depth), (x1, y)]


def build() -> BoardBuilder:
    b = BoardBuilder(copper=4, dielectric=0.2, planes=("In1.Cu", "In2.Cu"))
    for k, net in enumerate(TRUNK):
        y = TRUNK_PITCH * k
        b.pad("U1", str(k + 1), net, (0.0, y), size=(0.3, 0.3))
        b.track(net, [(0.0, y), (TERM_X, y)], width=W)
        b.pad("RN1", str(k + 1), net, (TERM_X, y), size=(0.3, 0.3))
        for ref, x in DRAMS.items():
            vx = x + VIA_STEP * k
            b.via(net, (vx, y), **VIA)
            top = STUB_TOP + (LONG_STUB[2] if (ref, net) == LONG_STUB[:2] else 0.0)
            b.track(net, [(vx, y), (vx, top)], layer="B.Cu", width=W)
            b.pad(ref, f"A{k + 1}", net, (vx, top), layer="B.Cu", size=(0.3, 0.3))
    row = 0
    for d, (ref, x) in enumerate(DRAMS.items()):
        for i, net in enumerate(lane_nets(d)):
            row += 1
            y = -ROW_PITCH * row
            b.pad("U1", f"L{row}", net, (0.0, y), size=(0.3, 0.3))
            b.track(net, [(0.0, y), (1.0, y)], width=W).via(net, (1.0, y), **VIA)
            end = x + LANE_X
            mid: list[tuple[float, float]] = []
            if d == DQS_EXTRA[0]:  # nested dips: row i turns down 0.5 mm further out than row i - 1
                mid = _dip(y, 8.0 - 0.5 * i, 14.0 + 0.5 * i, DQS_EXTRA[1] / 2)
            b.track(net, [(1.0, y), *mid, (end, y)], layer="B.Cu", width=W)
            b.pad(ref, f"D{i + 1}", net, (end, y), layer="B.Cu", size=(0.3, 0.3))
    for ref in ("U1", *DRAMS):
        b.value(ref, "FPGA" if ref == "U1" else "MT41K256M8")
    b.value("RN1", "VTT termination")
    y0 = -ROW_PITCH * row - DQS_EXTRA[1] / 2 - 2.0
    outline = (-2.0, TERM_X + 2.0, y0, STUB_TOP + LONG_STUB[2] + 2.0)
    b.edge = (outline[0], outline[2], outline[1], outline[3])
    rect = [(outline[0], outline[2]), (outline[1], outline[2]), (outline[1], outline[3]), (outline[0], outline[3])]
    b.zone("GND", "In1.Cu", rect).zone("GND", "In2.Cu", rect)
    return b


def project() -> str:
    rules = {
        "min_clearance": 0.1,
        "min_track_width": 0.1,
        "min_via_diameter": 0.3,
        "min_via_annular_width": 0.05,
        "min_through_hole_diameter": 0.15,
    }
    data = {"board": {"design_settings": {"rules": rules}}, "meta": {"filename": PRO.name, "version": 1}}
    return json.dumps(data, indent=2) + "\n"


def main() -> int:
    files = {PCB: build().text(), PRO: project()}
    if "--check" in sys.argv[1:]:
        bad = [p for p, text in files.items() if not p.is_file() or p.read_text(encoding="utf-8") != text]
        for p in files:
            print(f"{p.relative_to(ROOT)}: {'differs; rerun without --check' if p in bad else 'up to date'}")
        return 1 if bad else 0
    DIR.mkdir(parents=True, exist_ok=True)
    for p, text in files.items():
        p.write_text(text, encoding="utf-8")
        print(f"wrote {p.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
