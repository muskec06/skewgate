#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Write boards/mpsoc-fixture/: a synthetic board with a Zynq UltraScale+ and two DDR4 buses (phase-47/03, D-218).

Own work, generated here; not a real design. The pin names have the form of AMD UG1075 Table 1-4; which ball
carries which name is made up. U1 (x = 0) drives, straight across F.Cu over the ground plane In1:
- U2, a x16 DDR4 device on the processor's controller: nets PS_DQ0-15, address and command with `#`, clock PS_CK+/-,
  strobes and masks named after the chip (U2_LDQS+, U2_UDM#), as real boards have them;
- U3, a x16 device on the logic (bank 64): nets PL_DQ0-15, PL_DM0_N, PL_DQS0_T/_C, PL_CK_T/_C;
- J1, two clock inputs and a LED output on bank 65.
Trace widths meet the targets of UG583 (39 and 36 ohm, 50 ohm within 1 mm of the pads, 76 and 86 ohm pairs).

Seeded faults (nothing else is meant to be found):
1. PS_A3 (top row) runs DETOUR mm further than the clock of its bus;
2. PL_DQ15 (bottom row) runs DETOUR mm further than its strobe;
3. pl.xdc gives the LED LVCMOS33, bank 65 is supplied with 1.8 V;
4. pl.xdc makes a clock of REFCLK, which is on a QBC (strobe) pin that is not a GC pin.

Usage: python3 scripts/make_mpsoc_fixture.py [--check]   (--check: exit 1 if a file differs)
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from tests.fixtures.builder import BoardBuilder  # noqa: E402

DIR = ROOT / "boards" / "mpsoc-fixture"
PCB = DIR / "mpsoc-fixture.kicad_pcb"
PRO = DIR / "mpsoc-fixture.kicad_pro"
XDC = DIR / "pl.xdc"
LENGTH = 30.0
DETOUR = 4.0  # mm, about 23 ps
NECK, NECK_W, MAIN_W = 1.0, 0.17, 0.29  # 50 ohm next to the pads, 36.7 ohm between (0.1 mm over the plane, eps_r 4.3)
PAIR_W, PAIR_PITCH = 0.18, 0.30  # 82 ohm: within 10 % of both pair targets
ROW = 1.2
ADDR = [f"A{i}" for i in range(17)] + ["BA0", "BA1", "BG0", "ACT", "CS", "CKE", "ODT", "PAR"]
LOW = {"ACT", "CS"}  # active low: ACT# on the processor's bus, ACT_N on the other

Net = tuple[str, str, str]  # net, function at U1, function at the memory


def ps_bus() -> list[Net | tuple[Net, Net]]:
    """Rows of the processor's bus, top first (fault 1 is the top row)."""
    addr = sorted(ADDR, key=lambda n: n != "A3")
    out: list[Net | tuple[Net, Net]] = []
    for n in addr:
        sign = "#" if n in LOW else ""
        out.append((f"PS_{n}{sign}", f"PS_DDR_{n}{'_N' if n in LOW else ''}_504", n + sign))
    out.append((("PS_CK+", "PS_DDR_CK0_504", "CK_t"), ("PS_CK-", "PS_DDR_CK_N0_504", "CK_c")))
    for lane, half in enumerate("LU"):
        out += [(f"PS_DQ{8 * lane + i}", f"PS_DDR_DQ{8 * lane + i}_504", f"DQ{half}{i}") for i in range(8)]
        out.append((f"U2_{half}DM#", f"PS_DDR_DM{lane}_504", f"{half}DM#/{half}DBI#"))
        true = (f"U2_{half}DQS+", f"PS_DDR_DQS_P{lane}_504", f"{half}DQS")
        out.append((true, (f"U2_{half}DQS-", f"PS_DDR_DQS_N{lane}_504", f"{half}DQS#")))
    return out


def pl_bus() -> list[Net | tuple[Net, Net]]:
    """Rows of the logic's bus, bottom last (fault 2 is the bottom row)."""
    out: list[Net | tuple[Net, Net]] = []
    for k, n in enumerate(ADDR):
        low = "_N" if n in LOW else ""
        out.append(
            (f"PL_{n}{low}", f"IO_L{k // 2 + 1}{'PN'[k % 2]}_T{k // 13}U_N{k % 13}_66", n + ("_n" if low else ""))
        )
    out.append((("PL_CK_T", "IO_L13P_T2L_N0_GC_QBC_66", "CK_t"), ("PL_CK_C", "IO_L13N_T2L_N1_GC_QBC_66", "CK_c")))
    for lane, half in enumerate("LU"):
        true = (f"PL_DQS{lane}_T", f"IO_L{6 * lane + 1}P_T{lane}L_N0_DBC_64", f"DQS{half}_t")
        out.append((true, (f"PL_DQS{lane}_C", f"IO_L{6 * lane + 1}N_T{lane}L_N1_DBC_64", f"DQS{half}_c")))
        out.append((f"PL_DM{lane}_N", f"IO_L{6 * lane + 6}P_T{lane}U_N10_64", f"DM{half}_n/DBI{half}_n"))
        for i in range(8):
            pin = f"IO_L{6 * lane + 2 + i // 2}{'PN'[i % 2]}_T{lane}{'LU'[i // 4]}_N{i + 2}_64"
            out.append((f"PL_DQ{8 * lane + i}", pin, f"DQ{half}{i}"))
    return out


OTHER: list[Net] = [
    ("SYSCLK", "IO_L12P_T1U_N10_GC_65", ""),
    ("REFCLK", "IO_L7P_T1L_N0_QBC_AD13P_65", ""),
    ("LED", "IO_L2P_T0L_N2_65", ""),
]


class _Rows:
    """Lays one row per net or pair from U1 to its other part."""

    def __init__(self) -> None:
        self.b = BoardBuilder(copper=4, dielectric=0.1, planes=("In1.Cu", "In2.Cu"))
        self.y = 0.0
        self.pins: dict[str, int] = {}
        self.ports: dict[str, str] = {}  # net -> pin of U1

    def _pad(self, ref: str, net: str, x: float, y: float, function: str, height: float) -> None:
        self.pins[ref] = self.pins.get(ref, 0) + 1
        pin = f"{'ABCDEFGHJK'[self.pins[ref] // 20]}{self.pins[ref] % 20 + 1}"
        self.b.pad(ref, pin, net, (x, y), size=(0.3, height), function=function or None)
        if ref == "U1":
            self.ports[net] = pin

    def single(self, ref: str, row: Net, detour: float = 0.0) -> None:
        net, near, far = row
        self._pad("U1", net, 0.0, self.y, near, 0.3)
        self._pad(ref, net, LENGTH, self.y, far, 0.3)
        a, b = (NECK, self.y), (LENGTH - NECK, self.y)
        top = self.y + detour / 2  # a detour on an inner row crosses its neighbours: for t1.skew alone (gate 47)
        mid = [a, b] if not detour else [a, (10.0, self.y), (10.0, top), (20.0, top), (20.0, self.y), b]
        self.b.track(net, [(0.0, self.y), a], width=NECK_W).track(net, mid, width=MAIN_W)
        self.b.track(net, [b, (LENGTH, self.y)], width=NECK_W)
        self.y -= ROW

    def pair(self, ref: str, rows: tuple[Net, Net]) -> None:
        for k, (net, near, far) in enumerate(rows):
            y = self.y - k * PAIR_PITCH
            self._pad("U1", net, 0.0, y, near, PAIR_W)
            self._pad(ref, net, LENGTH, y, far, PAIR_W)
            self.b.track(net, [(0.0, y), (LENGTH, y)], width=PAIR_W)
        self.y -= ROW + PAIR_PITCH


FAULTS = {"PS_A3": DETOUR, "PL_DQ15": -DETOUR}  # net -> detour, up or down


def _lay(detours: dict[str, float] = FAULTS) -> _Rows:
    rows = _Rows()
    for ref, bus in (("U2", ps_bus()), ("J1", list(OTHER)), ("U3", pl_bus())):
        for row in bus:
            if isinstance(row[0], tuple):
                rows.pair(ref, row)  # type: ignore[arg-type]
            else:
                rows.single(ref, row, detours.get(row[0], 0.0))  # type: ignore[arg-type]
    b = rows.b
    for k, (net, function) in enumerate((("+1V2", "VCCO_64"), ("+1V8", "VCCO_65"), ("+1V2_PL", "VCCO_66"))):
        b.pad("U1", f"L{k + 1}", net, (-3.0, -ROW * k), size=(0.3, 0.3), function=function)
    b.value("U1", "XCZU3EG-1SFVC784E").value("U2", "DDR4 x16").value("U3", "DDR4 x16").value("J1", "connector")
    x0, x1, y0, y1 = -5.0, LENGTH + 2.0, rows.y - DETOUR, DETOUR
    b.edge = (x0, y0, x1, y1)
    rect = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    b.zone("GND", "In1.Cu", rect).zone("GND", "In2.Cu", rect)
    return rows


def build(detours: dict[str, float] = FAULTS) -> BoardBuilder:
    return _lay(detours).b


def xdc() -> str:
    """Constraints of the logic's pins as Vivado takes them; ports are the net names in lower case."""
    ports = _lay().ports
    out = ["# Generated by scripts/make_mpsoc_fixture.py"]
    for net, pin in ports.items():
        if not net.startswith("PL_") and net not in {n for n, _, _ in OTHER}:
            continue
        std = "POD12_DCI" if "DQ" in net or "DM" in net else "SSTL12_DCI"
        std = "DIFF_" + std if net.endswith(("_T", "_C")) else std
        std = {"SYSCLK": "LVCMOS18", "REFCLK": "LVCMOS18", "LED": "LVCMOS33"}.get(net, std)
        out.append(f"set_property -dict {{PACKAGE_PIN {pin} IOSTANDARD {std}}} [get_ports {net.lower()}]")
    out += [f"create_clock -period 10.000 -name {n} [get_ports {n}]" for n in ("sysclk", "refclk")]
    return "\n".join(out) + "\n"


def project() -> str:
    rules = {"min_clearance": 0.1, "min_track_width": 0.1}
    data = {
        "board": {"design_settings": {"rules": rules}},
        "meta": {"filename": PRO.name, "version": 1},
        "net_settings": {"classes": [{"name": "Default", "clearance": 0.1, "track_width": NECK_W}]},
    }
    return json.dumps(data, indent=2) + "\n"


def main() -> int:
    files = {PCB: build().text(), PRO: project(), XDC: xdc()}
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
