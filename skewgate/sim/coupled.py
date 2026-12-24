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
SIDE = 3.0  # stripline: side walls this many plane spacings away
FAR = 40.0  # microstrip: side walls and lid this many dielectric heights away
GROWTH = 1.3  # microstrip: height ratio of neighbouring cells in the air above
SNAP = 0.003  # trace width and gap meet the grid's columns within this share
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
    mask: float = 0.0  # solder mask: side-by-side outer strips are solved by sim/microstrip.py (D-193), an outer strip
    # over an inner one here, with a flat mask that also fills the copper layer beside the strip (D-208)
    mask_eps_r: float = 1.0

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
    along: np.ndarray  # per inner row 1..nz-2: weight of the edges along x (permittivity times height over length)
    across: np.ndarray  # per row of cells (nz - 1): weight of the edges along z
    strips: tuple[_Box, _Box]


def _column_width(cl: CoupledLine, d: float) -> float:
    """Cell width near `d` that divides both the trace width and the gap: the smallest one goes in exactly, and
    of the finer grids the first that meets the other within SNAP is taken, else the best (D-189)."""
    lengths = [v for v in (cl.width, abs(cl.gap)) if v > 0]
    small = min(lengths)
    start = max(1, math.ceil(small / d - 1e-9))
    best, width = math.inf, small / start
    for n in range(start, 2 * start + 1):
        dx = small / n
        error = max(abs(round(v / dx) * dx - v) / v for v in lengths)
        if error < best - 1e-12:
            best, width = error, dx
        if best <= SNAP:
            break
    return width


def _rows(height: float, d: float, grow: float = 1.0) -> np.ndarray:
    """Cell heights that add up to `height`: at most `d` at the bottom, each `grow` times the one below."""
    if height <= 0:
        return np.empty(0)
    n = math.ceil(height / d - 1e-9) if grow == 1 else math.ceil(math.log1p(height * (grow - 1) / d) / math.log(grow))
    rows = grow ** np.arange(max(1, n))
    return rows * height / rows.sum()


def _grid(cl: CoupledLine, cells: int, air: bool, refine: int = 1) -> _Grid:
    """Grid with a line on every horizontal material edge. `refine` splits each cell: the same cross-section on a
    finer grid, so that two solves differ by the grid alone."""
    if cl.mask > 0 and (cl.sep is None or cl.top is not None):
        raise ValueError("this grid has a solder mask over broadside outer strips only; use sim/microstrip.py")
    sizes = [cl.width, cl.height, cl.top or cl.height]
    if cl.sep is None or cl.gap > 0:
        sizes.append(abs(cl.gap))
    if cl.sep is not None:
        sizes.append(cl.sep)
    base = min(sizes)
    if cl.copper > 0:
        base = min(base, 5 * cl.copper)  # the copper spans >= 2 cells at the coarse level
    d = base / cells
    dx = _column_width(cl, d)
    w, gap = round(cl.width / dx), round(cl.gap / dx)
    if cl.top is not None:  # between planes the field dies off within a few plane spacings
        far, above, grow = SIDE * (cl.height + cl.copper + (cl.sep or 0.0) + cl.top), cl.top, 1.0
    else:  # microstrip: grounded lid and side walls far away (D-189)
        far = above = FAR * (cl.height + (cl.sep or 0.0))
        grow = GROWTH
    side = math.ceil(far / dx)
    er = 1.0 if air else cl.eps_r
    over = er if cl.top is not None else 1.0
    # layers from the plane up: height, permittivity (microstrip: air from the top of the dielectric)
    if cl.sep is None:
        layers = [(cl.height, er), (cl.copper, over), (above, over)]
    else:
        layers = [(cl.height, er), (cl.copper, er), (cl.sep, er), (cl.copper, over), (above, over)]
        if cl.mask > 0:
            cover = 1.0 if air else cl.mask_eps_r
            layers[3:4] = [(cl.copper, cover), (cl.mask, cover)]
    cells_z = [_rows(h, d, grow if n == len(layers) - 1 else 1.0) for n, (h, _) in enumerate(layers)]
    counts = [refine * len(c) for c in cells_z]
    dz = np.repeat(np.concatenate(cells_z) / refine, refine)
    eps = np.repeat([e for _, e in layers], counts)
    dx /= refine
    edge = eps * dz / dx
    left = refine * side
    right = left + refine * (w + gap)
    nx = max(left, right) + refine * (w + side) + 1

    def box(column: int, below: int) -> _Box:
        return column, column + refine * w, sum(counts[:below]), sum(counts[: below + 1])

    strips = (box(left, 1), box(right, 1 if cl.sep is None else 3))
    return _Grid(nx, len(dz) + 1, (edge[:-1] + edge[1:]) / 2, eps * dx / dz, strips)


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
    v = g.across
    diag = g.along[:, None] * wave + (v[:-1] + v[1:])[:, None]
    n = g.nz - 2
    up = np.empty_like(diag)  # what the rows below leave of each diagonal, and the same from above
    down = np.empty_like(diag)
    up[0], down[n - 1] = diag[0], diag[n - 1]
    for k in range(1, n):
        up[k] = diag[k] - v[k] ** 2 / up[k - 1]
        down[n - 1 - k] = diag[n - 1 - k] - v[n - k] ** 2 / down[n - k]
    out = np.empty((len(rows), len(rows), 2 * m))
    for b, kb in enumerate(rows):
        value = 1 / (up[kb - 1] + down[kb - 1] - diag[kb - 1])
        at = {kb: value}
        for k in range(kb + 1, rows[-1] + 1):  # away from the charge each row follows from the one before
            value = value * v[k - 1] / down[k - 1]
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


def solve_coupled(cl: CoupledLine, cells: int = 10, refine: int = 1) -> CoupledResult:
    """Capacitance entries of the cross-section with and without the dielectric. Stripline is
    homogeneous, so the air solve is the dielectric solve scaled by 1 / eps_r."""
    start = time.perf_counter()
    c11, c12 = _solve(_grid(cl, cells, False, refine))
    if cl.top is not None:
        a11, a12 = c11 / cl.eps_r, c12 / cl.eps_r
    else:
        a11, a12 = _solve(_grid(cl, cells, True, refine))
    return CoupledResult(c11, c12, a11, a12, time.perf_counter() - start)


def single_line(width: float, height: float, eps_r: float, copper: float, top: float) -> CoupledLine:
    """Stripline cross-section of one trace for its Z0 (phase-14/01): the same two-strip solve with
    the neighbour ISOLATED_GAP plane spacings away, where its effect on Z0 is below 0.01 %."""
    gap = ISOLATED_GAP * (height + copper + top)
    return CoupledLine(width, gap, height, eps_r, copper, top=top)


def solve_extrapolated(cl: CoupledLine, cells: int = 10) -> CoupledResult:
    """Richardson step over a grid of `cells` and its bisection: the strip-edge error of the
    finite-difference solve falls about linearly with the cell size, so 2 * fine - coarse
    removes most of it (D-060; within 0.5 % of Cohn's closed form on the stripline tests)."""
    a = solve_coupled(cl, cells)
    b = solve_coupled(cl, cells, refine=2)
    return CoupledResult(
        2 * b.c11 - a.c11,
        2 * b.c12 - a.c12,
        2 * b.c11_air - a.c11_air,
        2 * b.c12_air - a.c12_air,
        a.seconds + b.seconds,
    )
