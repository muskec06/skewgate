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

CONSTRAINTS: dict[str, Path] = {
    "bus_matched": BUS,
    "bus_skewed": BUS,
    "open_net": BASE,
    "plane_split": BASE,
    "tight_parallel": BASE,
}

TIER1: dict[str, list[tuple[str, str]]] = {
    "bus_matched": [],
    "bus_skewed": [("t1.skew", "DQ7")],
    "open_net": [("t1.open_net", "RST")],
    "plane_split": [],  # its reference-plane finding is a tier-2 check (phase 3)
    "tight_parallel": [("t1.parallel_spacing", "A / B")],
}
