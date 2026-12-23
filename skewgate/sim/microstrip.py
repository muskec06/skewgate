# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Speed and Z0 of an outer-layer trace, the speed also as a pair, under solder mask (phase-29/01, 38/01).

A 2D electrostatic solve of the half cross-section (own code, numpy only). The cut runs through
the middle of the trace (single) or of the gap (pair), so each mode is one solve: single and even
mode mirror the field at the cut, odd mode holds it at 0 V. The capacitance per length with the
dielectrics (C) and with air (C0) gives
    eps_eff = C / C0,   delay = sqrt(eps_eff) / c,   Z0 = 1 / (c sqrt(C C0)).

The mask is conformal: `mask` thick on the substrate and on the top and sides of the copper, with
square corners. The grid has its lines on every material edge (a 0.01 mm mask is met exactly, which
the uniform grid of sim/coupled.py cannot do in reasonable time) and grows away from them. The
linear system is solved directly, row by row (block elimination), so there is no iteration limit.
Capacitance comes from the field energy; a Richardson step over the grid and its bisection removes
the first-order error of the strip edges. Quasi-static: no frequency dependence, no loss.
"""

from __future__ import annotations

import math
import time
from dataclasses import dataclass, replace
from itertools import pairwise

import numpy as np
from numpy.typing import NDArray

from skewgate.board.delay import StackupDelays, ps_per_mm

GROWTH = 1.5  # cell-size ratio between neighbours on the coarse grid
FAR = 40.0  # side wall and lid at this many times (height + copper + width + gap / 2)
MAX_FIRST = 0.25  # largest first cell at a material edge, as a fraction of the shorter interval

ZDIFF_OUTER_SOURCE = (
    "Kirschning/Jansen, Accurate wide-range design equations for the frequency-dependent characteristic of parallel "
    "coupled microstrip lines, IEEE Trans. MTT-32, 1984"
)
Z0_OUTER_SOURCE = "Hammerstad/Jensen, Accurate models for microstrip computer-aided design, IEEE MTT-S Digest, 1980"
FREE_SPACE_OHM = 376.730313668  # CODATA 2018: 1 / (c eps0)
Floats = NDArray[np.float64]


@dataclass(frozen=True)
class OuterSection:
    """Trace (or symmetric pair, `gap` set) over its plane; lengths in mm. `mask` 0: bare copper."""

    width: float
    height: float
    eps_r: float
    copper: float
    gap: float | None = None  # edge to edge
    mask: float = 0.0
    mask_eps_r: float = 1.0

    def __post_init__(self) -> None:
        if self.width <= 0 or self.height <= 0 or self.copper < 0 or self.mask < 0:
            raise ValueError(f"not a trace cross-section: {self}")
        if self.gap is not None and self.gap <= 0:
            raise ValueError(f"pair gap must be positive, got {self.gap}")


@dataclass(frozen=True)
class OuterSpeed:
    """Solved speed of a section: `single` for a lone trace, `odd` and `even` for a pair (ps/mm)."""

    single: float | None
    odd: float | None
    even: float | None
    seconds: float


def _marks(points: list[float]) -> list[float]:
    out: list[float] = []
    for p in sorted(points):
        if not out or p - out[-1] > 1e-9:
            out.append(p)
    return out


def _lines(marks: list[float], first: float, level: int) -> Floats:
    """Grid lines through every mark: cells start at `first` next to a mark and grow by GROWTH
    toward the middle of the interval (toward the far end in the last one); then `level` bisections."""
    xs = [marks[0]]
    for n, (a, b) in enumerate(pairwise(marks)):
        open_end = n == len(marks) - 2
        span = b - a if open_end else (b - a) / 2
        steps = [min(first, MAX_FIRST * (b - a))]
        while sum(steps) < span:
            steps.append(steps[-1] * GROWTH)
        scale = span / sum(steps)
        up = np.cumsum([s * scale for s in steps])
        xs += [a + float(u) for u in up]
        if not open_end:
            xs += [b - float(u) for u in up[-2::-1]] + [b]
    grid = np.asarray(xs, dtype=np.float64)
    for _ in range(level):
        fine = np.empty(2 * len(grid) - 1)
        fine[::2] = grid
        fine[1::2] = (grid[:-1] + grid[1:]) / 2
        grid = fine
    return grid


def _capacitance(s: OuterSection, odd: bool, air: bool, level: int) -> float:
    """C / eps0 per trace. Node potentials minimise the field energy of the bilinear edges."""
    x0 = 0.0 if s.gap is None else s.gap / 2
    x1 = x0 + (s.width / 2 if s.gap is None else s.width)
    top = s.height + s.copper
    far = FAR * (s.height + s.copper + x1)
    sizes = [s.width, s.height, *([s.copper] if s.copper else []), *([s.gap] if s.gap else [])]
    first = min(sizes) / 8
    xm = [0.0, x0, x1, x1 + s.mask, x1 + far]
    if s.gap is not None:
        xm.append(max(0.0, x0 - s.mask))
    x = _lines(_marks(xm), first, level)
    z = _lines(_marks([0.0, s.height, s.height + s.mask, top, top + s.mask, top + far]), first, level)
    dx, dz = np.diff(x), np.diff(z)
    xc, zc = (x[:-1] + x[1:]) / 2, (z[:-1] + z[1:]) / 2
    eps = np.ones((len(dz), len(dx)))
    if not air:
        over = (xc > x0 - s.mask) & (xc < x1 + s.mask)  # columns whose mask lies on the copper
        eps[zc < s.height + s.mask, :] = s.mask_eps_r
        eps[np.ix_(zc < top + s.mask, over)] = s.mask_eps_r
        eps[zc < s.height, :] = s.eps_r
    # edge weights: permittivity times half the cell on each side, over the edge length
    ex = np.zeros((len(z), len(dx)))
    ex[1:] += eps * dz[:, None] / 2
    ex[:-1] += eps * dz[:, None] / 2
    ex /= dx
    ez = np.zeros((len(dz), len(x)))
    ez[:, 1:] += eps * dx / 2
    ez[:, :-1] += eps * dx / 2
    ez /= dz[:, None]
    tol = 1e-9
    strip = np.outer((z > s.height - tol) & (z < top + tol), (x > x0 - tol) & (x < x1 + tol))
    fixed = strip.copy()
    fixed[0, :] = fixed[-1, :] = True
    fixed[:, -1] = True
    if odd:
        fixed[:, 0] = True
    phi = _potential(ex, ez, fixed, strip.astype(np.float64))
    energy = float((ex * np.diff(phi, axis=1) ** 2).sum() + (ez * np.diff(phi, axis=0) ** 2).sum())
    return 2 * energy if s.gap is None else energy


def _potential(ex: Floats, ez: Floats, fixed: NDArray[np.bool_], volts: Floats) -> Floats:
    """Direct solve of the 5-point system, block elimination over the rows."""
    nz, nx = fixed.shape
    gain: list[Floats] = []
    part: list[Floats] = []
    idx: NDArray[np.intp] = np.arange(nx, dtype=np.intp)
    for k in range(nz):
        free = ~fixed[k]
        down = ez[k - 1] * free if k else np.zeros(nx)
        up = ez[k] * free if k < nz - 1 else np.zeros(nx)
        a = np.zeros((nx, nx))
        a[idx[1:], idx[:-1]] = -ex[k] * free[1:]
        a[idx[:-1], idx[1:]] = -ex[k] * free[:-1]
        a[idx, idx] = np.where(free, down + up - a.sum(axis=1), 1.0)
        rhs = np.where(free, 0.0, volts[k])
        if k:
            a -= down[:, None] * gain[-1]
            rhs = rhs + down * part[-1]
        sol = np.linalg.solve(a, np.column_stack([np.diag(up), rhs]))
        gain.append(sol[:, :-1])
        part.append(sol[:, -1])
    phi = np.zeros((nz, nx))
    phi[-1] = part[-1]
    for k in range(nz - 2, -1, -1):
        phi[k] = part[k] + gain[k] @ phi[k + 1]
    return phi


def eps_eff(s: OuterSection, odd: bool = False, level: int = 0) -> float:
    """C / C0 of the trace, or of the pair's odd (else even) mode, extrapolated from two grids."""
    c, c_air = (2 * _capacitance(s, odd, air, level + 1) - _capacitance(s, odd, air, level) for air in (False, True))
    return c / c_air


def _z(s: OuterSection, odd: bool, level: int) -> float:
    c, c_air = (2 * _capacitance(s, odd, air, level + 1) - _capacitance(s, odd, air, level) for air in (False, True))
    return FREE_SPACE_OHM / math.sqrt(c * c_air)


def pair_zdiff(s: OuterSection, level: int = 1) -> float:
    """Zdiff = 2 Zodd of the pair in ohm, extrapolated from two grids (phase-39/02)."""
    if s.gap is None:
        raise ValueError("pair_zdiff takes a pair (gap set)")
    return 2 * _z(s, True, level)


def pair_kb(s: OuterSection) -> float:
    """Saturated near-end coupling Kb = (Cm/C + Lm/L) / 4 of the pair (phase-40/02), on the coarse grid alone: 0.4 to
    1.5 % above the extrapolated value and seven times faster (tests/test_microstrip.py)."""
    if s.gap is None:
        raise ValueError("pair_kb takes a pair (gap set)")
    odd, odd_air, even, even_air = (_capacitance(s, odd, air, 0) for odd in (True, False) for air in (False, True))
    return ((odd - even) / (odd + even) + (odd_air - even_air) / (odd_air + even_air)) / 4


def line_z0(s: OuterSection, level: int = 1) -> float:
    """Z0 of the lone trace in ohm, extrapolated from two grids. Within 0.5 % of Hammerstad/Jensen 1980 with
    their thickness correction (tests/test_microstrip.py)."""
    if s.gap is not None:
        raise ValueError("line_z0 takes a lone trace")
    return _z(s, False, level)


def eps_eff_fast(s: OuterSection, odd: bool = False) -> float:
    """C / C0 on the coarse grid alone, about 7 times faster: most of the grid error is the same in
    C and C0 and cancels. The speed stays within 0.2 % of `eps_eff` (tests/test_outer_speed.py)."""
    return _capacitance(s, odd, False, 0) / _capacitance(s, odd, True, 0)


def solve_speed(s: OuterSection, level: int = 0) -> OuterSpeed:
    """Delay per mm of the section; with a mask of thickness 0 or eps_r 1 this is bare microstrip."""
    start = time.perf_counter()
    if s.gap is None:
        single, odd, even = ps_per_mm(eps_eff(s, level=level)), None, None
    else:
        single = None
        odd, even = (ps_per_mm(eps_eff(s, odd=o, level=level)) for o in (True, False))
    return OuterSpeed(single, odd, even, time.perf_counter() - start)


def outer_section(
    delays: StackupDelays, layer: str, width: float, gap: float | None = None
) -> tuple[OuterSection, str | None] | None:
    """Cross-section of a trace on an outer layer and, when the stackup does not describe the mask or
    the copper thickness, a note that it was left out. None on inner layers and
    where the stackup lacks height or eps_r."""
    got = delays.outer_dielectric(layer)
    if got is None or width <= 0:
        return None
    height, er = got
    copper, mask = delays.copper_thickness(layer), delays.solder_mask(layer)
    section = OuterSection(width, height, er, copper or 0.0, gap)
    notes: list[str] = []
    if not copper:
        notes.append("no copper thickness in the stackup, solved with thin copper")
    if mask is None or not mask.thickness:
        notes.append("no solder mask thickness in the stackup, solved without mask")
    elif not mask.epsilon_r:
        notes.append("solder mask has no eps_r in the stackup, solved without mask")
    else:
        section = replace(section, mask=mask.thickness, mask_eps_r=mask.epsilon_r)
    return section, f"{layer}: {'; '.join(notes)}" if notes else None
