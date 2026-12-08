# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Machine-readable form of tests/fixtures/README.md: (rule_id, subject) per fixture and tier.

Only skewgate's own rules (prefix "t<tier>.") are compared; kicad.* findings
depend on the installed KiCad and are not part of the expectation.
"""

from __future__ import annotations

from pathlib import Path

_DIR = Path(__file__).parent / "constraints"
BUS = _DIR / "bus.yaml"  # DQ delay group + spacing
BASE = _DIR / "base.yaml"  # spacing only
PLANE = _DIR / "plane.yaml"  # layer roles + reference group + spacing
STUB = _DIR / "stub.yaml"  # via stub limit
XTALK = _DIR / "xtalk.yaml"  # crosstalk screen limit
DECOUPLING = _DIR / "decoupling.yaml"  # decoupling count and distance
FPGA = _DIR / "fpga.yaml"  # fpga pins against fpga.xdc (includes the artix7 pack)

CONSTRAINTS: dict[str, Path] = {
    "bus_matched": BUS,
    "bus_skewed": BUS,
    "open_net": BASE,
    "plane_split": PLANE,
    "tight_parallel": BASE,
    "via_stub": STUB,
    "decoupling": DECOUPLING,
    "fpga_pins": FPGA,
}

TIER1: dict[str, list[tuple[str, str]]] = {
    "bus_matched": [],
    "bus_skewed": [("t1.skew", "DQ7")],
    "open_net": [("t1.open_net", "RST")],
    "plane_split": [],  # its reference-plane finding is tier 2 (TIER2)
    "tight_parallel": [("t1.parallel_spacing", "A / B")],
    "via_stub": [],
    "decoupling": [],
    "fpga_pins": [],
}

# Tier 2 runs tiers 1 and 2: tier-1 expectations plus the tier-2 findings.
TIER2: dict[str, list[tuple[str, str]]] = {
    name: [*TIER1[name], *extra]
    for name, extra in {
        "bus_matched": [],
        "bus_skewed": [],
        "open_net": [],
        "plane_split": [("t2.reference_plane", "CLK")],
        "tight_parallel": [],
        "via_stub": [("t2.via_stub", "HS")],
        "decoupling": [("t2.decoupling", "C4 VCC"), ("t2.decoupling", "U2 VCC")],
        "fpga_pins": [
            ("t2.fpga_pins", "clk"),
            ("t2.fpga_pins", "dq[0]"),
            ("t2.fpga_pins", "dq[1]"),
            ("t2.fpga_pins", "led"),
        ],
    }.items()
}
