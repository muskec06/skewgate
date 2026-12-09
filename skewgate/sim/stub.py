# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Via-stub quarter-wave resonance (phase-11/02).

An unused via barrel is an open-ended stub: its input impedance falls to zero where the stub is a
quarter wavelength long, f = c / (4 L sqrt(eps_r)), with L the stub length (copper center to
copper center, D-023) and eps_r of the dielectric the barrel passes. Pad and antipad capacitance
are ignored and lower the real resonance; the check keeps a margin over the signal band (D-074).
"""

from __future__ import annotations

import math

C_MM_PER_S = 2.99792458e11
STUB_SOURCE = (
    "Pozar, Microwave Engineering, 4th ed., 2012, sec. 2.3 (open-circuited stub, Zin = 0 at a quarter "
    "wavelength): f = c / (4 L sqrt(eps_r))"
)
STUB_MARGIN = 2.0  # resonance must lie above 2 x the T3 f_max: skewgate screening value (D-074)


def stub_resonance_hz(length_mm: float, eps_r: float) -> float:
    """Quarter-wave resonance of an open stub; inf for a zero-length stub."""
    if length_mm <= 0:
        return math.inf
    return C_MM_PER_S / (4 * length_mm * math.sqrt(eps_r))
