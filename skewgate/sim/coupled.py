# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Coupled-line cross-section solve: crosstalk coefficients of two parallel traces (D-060).

A 2D electrostatic finite-difference solve of the cross-section (own code, numpy): two
equal strips at edge gap `gap` over a plane (microstrip, with a far grounded lid) or between two
planes (stripline, `top` set). Strip 1 at 1 V, strip 2 at 0 V gives the Maxwell capacitance
entries C11, C12 from the discrete flux (Gauss) around each strip; the same solve with air gives
C11_0, C12_0, and L = C0^-1 / c^2. Then (Bogatin 2009 ch. 10)
    Kb = (Cm/C + Lm/L) / 4,   Cm/C = -C12/C11,   Lm/L = -C12_0/C11_0,
the saturated near-end noise as a fraction of the aggressor swing. The board's coupled lengths
enter through the same sum along the route the T2 screen uses (D-160, D-161).
"""

from __future__ import annotations

import math
import time
from dataclasses import dataclass

import numpy as np

ETA0 = 376.730313668  # ohm, free-space wave impedance
ZDIFF_SOURCE = "Cohn, Shielded coupled-strip transmission line, IRE Trans. MTT-3, 1955 (Zdiff = 2 Z0o)"
Z0_STRIPLINE_SOURCE = "Cohn, Characteristic impedance of the shielded-strip transmission line, IRE Trans. MTT-2, 1954"
ISOLATED_GAP = 3.0  # single line: neighbour this many plane spacings away (coupling < 0.01 % of Z0)
NEXT_SOURCE = "Bogatin, Signal and Power Integrity - Simplified, 2nd ed., 2009, ch. 10 (Kb, near-end saturation)"


class SolveError(RuntimeError):
    pass


@dataclass(frozen=True)
class CoupledLine:
    """Two parallel equal strips; lengths in mm. `top` set: stripline with a plane that far
    above the (upper) strip top (same eps_r), else microstrip. `sep` set: broadside pair, strip 2
    on the layer above strip 1 with `sep` of dielectric between them (stripline only); `gap` is
    then the horizontal edge gap and may be negative (overlap, -width = stacked)."""

    width: float
    gap: float  # edge to edge
    height: float  # dielectric between strip 1 and the plane below
    eps_r: float
    copper: float = 0.035
    top: float | None = None
    sep: float | None = None

    @property
    def pitch(self) -> float:
        return self.width + self.gap


@dataclass(frozen=True)
class CoupledResult:
    """Maxwell capacitance entries per unit length divided by eps0 (dimensionless)."""

    c11: float
    c12: float
    c11_air: float
    c12_air: float
    seconds: float

    @property
    def kb(self) -> float:
        return (-self.c12 / self.c11 - self.c12_air / self.c11_air) / 4

    @property
    def kf_ratio(self) -> float:
        """Cm/C - Lm/L: zero in a homogeneous dielectric (no far-end crosstalk)."""
        return -self.c12 / self.c11 + self.c12_air / self.c11_air

    def _z(self, c: float, c_air: float) -> float:
        return ETA0 / math.sqrt(c * c_air)

    @property
    def z0(self) -> float:
        """Single-line impedance with the neighbour grounded."""
        return self._z(self.c11, self.c11_air)

    @property
    def z_even(self) -> float:
        return self._z(self.c11 + self.c12, self.c11_air + self.c12_air)

    @property
    def z_odd(self) -> float:
        return self._z(self.c11 - self.c12, self.c11_air - self.c12_air)


type _Box = tuple[int, int, int, int]  # first and last column, first and last row


@dataclass(frozen=True)
class _Grid:
    nx: int
    nz: int
    eps: np.ndarray  # per row of cells (nz - 1): the dielectrics are horizontal layers
    strips: tuple[_Box, _Box]


def _grid(cl: CoupledLine, cells: int, air: bool) -> _Grid:
    sizes = [cl.width, cl.height, cl.top or cl.height]
    if cl.sep is None or cl.gap > 0:
        sizes.append(abs(cl.gap))
    if cl.sep is not None:
        sizes.append(cl.sep)
    base = min(sizes)
    if cl.copper > 0:
        base = min(base, 5 * cl.copper)  # the copper spans >= 2 cells at the coarse level
    d = base / cells
    above = cl.top if cl.top is not None else 8 * cl.height  # microstrip: grounded lid far above
    side = 8 * cl.height
    half = cl.pitch / 2 + cl.width / 2 + side
    nx = 2 * round(half / d) + 1
    zt = cl.height + cl.copper
    z2 = zt + cl.sep if cl.sep is not None else cl.height  # bottom of strip 2
    stack = zt if cl.sep is None else z2 + cl.copper
    nz = round((stack + above) / d) + 1
    x0 = -(nx // 2) * d
    er = 1.0 if air else cl.eps_r
    surface = cl.height if cl.sep is None else z2  # microstrip: top of the dielectric
    inside = (np.arange(nz - 1) + 0.5) * d < surface
    eps = np.where(inside | (cl.top is not None), er, 1.0)
    p2, w2 = cl.pitch / 2, cl.width / 2

    def box(yc: float, zb: float) -> _Box:
        k0 = round(zb / d)
        return (
            round((yc - w2 - x0) / d),
            round((yc + w2 - x0) / d),
            k0,
            max(k0, round((zb + cl.copper) / d)),
        )

    return _Grid(nx, nz, eps, (box(-p2, cl.height), box(p2, z2)))


def _outline(box: _Box) -> list[tuple[int, int]]:
    """(row, column) of the strip's outer nodes. The nodes inside carry no charge."""
    i0, i1, k0, k1 = box
    return [(k, i) for k in range(k0, k1 + 1) for i in range(i0, i1 + 1) if k in (k0, k1) or i in (i0, i1)]


def _green(g: _Grid, rows: list[int]) -> np.ndarray:
    """C[a, b, n]: the potential on rows[a] of a unit charge on rows[b] is (C[n = |i - j|] - C[n = i + j]) / (nx - 1)
    for columns i and j, on the grid without strips and with all four sides at 0 V.

    Sine functions along x turn the difference equations into one tridiagonal system along z per wave
    number (Hockney 1965), as the permittivity changes with z alone; solved for all wave numbers at once."""
    m = g.nx - 1
    wave = 2 - 2 * np.cos(np.pi * np.arange(1, m) / m)
    side = (g.eps[:-1] + g.eps[1:]) / 2  # horizontal edges of the rows 1..nz-2: mean of the cells below and above
    diag = side[:, None] * wave + (g.eps[:-1] + g.eps[1:])[:, None]
    n = g.nz - 2
    up = np.empty_like(diag)  # what the rows below leave of each diagonal, and the same from above
    down = np.empty_like(diag)
    up[0], down[n - 1] = diag[0], diag[n - 1]
    for k in range(1, n):
        up[k] = diag[k] - g.eps[k] ** 2 / up[k - 1]
        down[n - 1 - k] = diag[n - 1 - k] - g.eps[n - k] ** 2 / down[n - k]
    out = np.empty((len(rows), len(rows), 2 * m))
    for b, kb in enumerate(rows):
        value = 1 / (up[kb - 1] + down[kb - 1] - diag[kb - 1])
        at = {kb: value}
        for k in range(kb + 1, rows[-1] + 1):  # away from the charge each row follows from the one before
            value = value * g.eps[k - 1] / down[k - 1]
            at[k] = value
        for a in range(b, len(rows)):
            spectrum = np.zeros(m + 1)
            spectrum[1:m] = at[rows[a]]
            out[a, b] = out[b, a] = np.fft.irfft(spectrum, 2 * m) * m
    return out


def _solve(g: _Grid) -> tuple[float, float]:
    """Laplace with strip 1 at 1 V, strip 2 and the planes at 0 V: (Q1, Q2) / eps0.

    Direct solve of the five-point difference equations: the charges on the strips' outer nodes that give
    the strips these potentials. A strip's charge is the discrete flux on the edges that leave it."""
    first, second = _outline(g.strips[0]), _outline(g.strips[1])
    nodes = np.array(first + second)
    rows = sorted({int(k) for k in nodes[:, 0]})
    if rows[0] < 1 or rows[-1] > g.nz - 2:
        raise SolveError("a strip touches a plane on this grid")
    green = _green(g, rows)
    row = np.searchsorted(np.array(rows), nodes[:, 0])
    col = nodes[:, 1]
    a, b = np.ix_(row, row)
    potential = (green[a, b, np.abs(col[:, None] - col)] - green[a, b, col[:, None] + col]) / (g.nx - 1)
    try:
        charge = np.linalg.solve(potential, np.arange(len(nodes)) < len(first))
    except np.linalg.LinAlgError as exc:
        raise SolveError(f"cross-section solve failed: {exc}") from exc
    return float(charge[: len(first)].sum()), float(charge[len(first) :].sum())


def solve_coupled(cl: CoupledLine, cells: int = 10) -> CoupledResult:
    """Capacitance entries of the cross-section with and without the dielectric. Stripline is
    homogeneous, so the air solve is the dielectric solve scaled by 1 / eps_r."""
    start = time.perf_counter()
    c11, c12 = _solve(_grid(cl, cells, air=False))
    if cl.top is not None:
        a11, a12 = c11 / cl.eps_r, c12 / cl.eps_r
    else:
        a11, a12 = _solve(_grid(cl, cells, air=True))
    return CoupledResult(c11, c12, a11, a12, time.perf_counter() - start)


def single_line(width: float, height: float, eps_r: float, copper: float, top: float) -> CoupledLine:
    """Stripline cross-section of one trace for its Z0 (phase-14/01): the same two-strip solve with
    the neighbour ISOLATED_GAP plane spacings away, where its effect on Z0 is below 0.01 %."""
    gap = ISOLATED_GAP * (height + copper + top)
    return CoupledLine(width, gap, height, eps_r, copper, top=top)


def solve_extrapolated(cl: CoupledLine, cells: int = 10) -> CoupledResult:
    """Richardson step over grids of `cells` and 2 * `cells`: the strip-edge error of the
    finite-difference solve falls about linearly with the cell size, so 2 * fine - coarse
    removes most of it (D-060; within 0.5 % of Cohn's closed form on the stripline tests)."""
    a = solve_coupled(cl, cells)
    b = solve_coupled(cl, 2 * cells)
    return CoupledResult(
        2 * b.c11 - a.c11,
        2 * b.c12 - a.c12,
        2 * b.c11_air - a.c11_air,
        2 * b.c12_air - a.c12_air,
        a.seconds + b.seconds,
    )
