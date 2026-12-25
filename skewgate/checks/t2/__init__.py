# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Tier 2: checks under 5 min on the reference board."""

from skewgate.checks.t2 import crosstalk as crosstalk
from skewgate.checks.t2 import decoupling as decoupling
from skewgate.checks.t2 import fpga_pins as fpga_pins
from skewgate.checks.t2 import impedance as impedance
from skewgate.checks.t2 import kicad_drc as kicad_drc
from skewgate.checks.t2 import reference as reference
from skewgate.checks.t2 import return_via as return_via
from skewgate.checks.t2 import track_stub as track_stub
from skewgate.checks.t2 import via_stub as via_stub

__all__ = [
    "crosstalk",
    "decoupling",
    "fpga_pins",
    "impedance",
    "kicad_drc",
    "reference",
    "return_via",
    "track_stub",
    "via_stub",
]
