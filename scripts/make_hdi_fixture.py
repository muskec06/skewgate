#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Write boards/hdi-fixture/hdi-fixture.kicad_pcb: a synthetic 8-layer HDI board (D-067).

Own work, generated here; not a real design. One DDR-style byte lane (DQ0-7, DQS0_P/N) runs
from U1 (x = 0) to U2 (x = 30):
- DQ0-DQ3 and the DQS0 pair on In2.Cu through blind laser vias F.Cu-In2.Cu;
- DQ4-DQ6 on In5.Cu through blind F.Cu-In2.Cu plus buried In2.Cu-In5.Cu vias;
- GND pins tie to the In1.Cu plane with micro vias F.Cu-In1.Cu;
- buried GND vias In1.Cu-In6.Cu 0.5 mm from the DQ4 and DQ6 buried vias carry the return
  current from In1/In3 to In6 (phase-15/01).
Stackup: F sig / In1 GND / In2 sig / In3 GND / In4 VDD / In5 sig / In6 GND / B sig, 0.1 mm
dielectrics (eps_r 4.3), 35 um copper.

Seeded faults (everything else is meant to be clean):
1. DQ7 uses through vias: stub from In2.Cu to B.Cu (t2.via_stub);
2. DQ3 carries a 3 mm meander: skew to DQS0 above 10 ps (t1.skew);
3. the In6.Cu GND plane has a slot under DQ5 at x 14-16 mm (t2.reference_plane);
4. DQ5's buried vias have no GND return via within 1 mm (t2.return_via; the nearest is 1.24 mm).

Usage: python3 scripts/make_hdi_fixture.py [--check]   (--check: exit 1 if the file differs)
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from tests.fixtures.builder import BoardBuilder  # noqa: E402

OUT = ROOT / "boards" / "hdi-fixture" / "hdi-fixture.kicad_pcb"
W = 0.1  # track width, mm
PITCH = 0.8
X1, X2 = 0.0, 30.0
LANE = [f"DQ{i}" for i in range(8)] + ["DQS0_P", "DQS0_N"]
SLOT = (14.0, 16.0, 3.7, 4.3)  # x0, x1, y0, y1 of the gap in the In6.Cu GND plane


def _rect(x0: float, x1: float, y0: float, y1: float) -> list[tuple[float, float]]:
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


def _meander(y: float, x0: float, bumps: int, height: float) -> list[tuple[float, float]]:
    pts: list[tuple[float, float]] = []
    for k in range(bumps):
        x = x0 + 0.6 * k
        pts += [(x, y), (x, y + height), (x + 0.3, y + height), (x + 0.3, y)]
    return pts


def build() -> BoardBuilder:
    b = BoardBuilder(copper=8, dielectric=0.1, planes=("In1.Cu", "In3.Cu", "In4.Cu", "In6.Cu"))
    for i, net in enumerate(LANE):
        y = PITCH * i
        b.pad("U1", str(i + 1), net, (X1, y), size=(0.3, 0.3)).pad("U2", str(i + 1), net, (X2, y), size=(0.3, 0.3))
    for ref, x in (("U1", X1), ("U2", X2)):
        b.pad(ref, "99", "GND", (x, -PITCH), size=(0.3, 0.3))
        vx = x + 0.5 if x == X1 else x - 0.5
        b.track("GND", [(x, -PITCH), (vx, -PITCH)], width=W)
        b.via("GND", (vx, -PITCH), span=("F.Cu", "In1.Cu"), size=0.3, drill=0.1, kind="micro")

    a, z = X1 + 0.5, X2 - 0.5
    for i, net in enumerate(LANE[:8]):
        y = PITCH * i
        b.track(net, [(X1, y), (a, y)], width=W).track(net, [(z, y), (X2, y)], width=W)
        if i == 7:  # seeded fault 1: through vias leave an In2.Cu-B.Cu stub
            b.via(net, (a, y)).via(net, (z, y))
            b.track(net, [(a, y), (z, y)], layer="In2.Cu", width=W)
            continue
        for vx in (a, z):
            b.via(net, (vx, y), span=("F.Cu", "In2.Cu"), size=0.25, drill=0.1)
        if i < 4:
            mid = _meander(y, 10.0, 5, 0.3) if i == 3 else []  # seeded fault 2: DQ3 +3 mm
            b.track(net, [(a, y), *mid, (z, y)], layer="In2.Cu", width=W)
        else:  # In5.Cu through a buried via next to the blind one
            b.track(net, [(a, y), (a + 0.5, y)], layer="In2.Cu", width=W)
            b.track(net, [(z - 0.5, y), (z, y)], layer="In2.Cu", width=W)
            for vx in (a + 0.5, z - 0.5):
                b.via(net, (vx, y), span=("In2.Cu", "In5.Cu"), size=0.3, drill=0.15, kind="buried")
                if i != 5:  # seeded fault 4: no return via next to DQ5's buried vias
                    gx, gy = vx + (0.3 if vx < X2 / 2 else -0.3), y - 0.4 if i == 4 else y + 0.4
                    b.via("GND", (gx, gy), span=("In1.Cu", "In6.Cu"), size=0.3, drill=0.15, kind="buried")
            b.track(net, [(a + 0.5, y), (z - 0.5, y)], layer="In5.Cu", width=W)

    yp, yn = PITCH * 8, PITCH * 9  # DQS0 pair: pads 0.8 mm apart, 0.3 mm edge gap on In2.Cu
    for net, y, yr in (("DQS0_P", yp, yp + 0.2), ("DQS0_N", yn, yn - 0.2)):
        b.track(net, [(X1, y), (a, y)], width=W).track(net, [(z, y), (X2, y)], width=W)
        for vx in (a, z):
            b.via(net, (vx, y), span=("F.Cu", "In2.Cu"), size=0.25, drill=0.1)
        b.track(net, [(a, y), (a + 0.4, yr), (z - 0.4, yr), (z, y)], layer="In2.Cu", width=W)

    outline = (-2.0, 32.0, -2.0, 9.5)
    b.edge = (outline[0], outline[2], outline[1], outline[3])
    for layer in ("In1.Cu", "In3.Cu"):
        b.zone("GND", layer, _rect(*outline))
    b.zone("VDD", "In4.Cu", _rect(*outline))
    x0, x1, y0, y1 = SLOT  # seeded fault 3: In6.Cu GND plane slot under DQ5
    parts = [
        (outline[0], x0, outline[2], outline[3]),
        (x1, outline[1], outline[2], outline[3]),
        (x0, x1, outline[2], y0),
        (x0, x1, y1, outline[3]),
    ]
    for k, r in enumerate(parts):  # touching outlines: distinct priorities for KiCad's DRC
        b.zone("GND", "In6.Cu", _rect(*r), priority=k)
    return b


def main() -> int:
    text = build().text()
    if "--check" in sys.argv[1:]:
        same = OUT.is_file() and OUT.read_text(encoding="utf-8") == text
        print(f"{OUT.relative_to(ROOT)}: {'up to date' if same else 'differs; rerun without --check'}")
        return 0 if same else 1
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(text, encoding="utf-8")
    print(f"wrote {OUT.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
