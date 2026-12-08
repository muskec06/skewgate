# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Coupled-line cross-section solve: crosstalk coefficients of two parallel traces (D-060).

A 2D electrostatic finite-difference solve of the cross-section (own code, pure Python): two
equal strips at edge gap `gap` over a plane (microstrip, with a far grounded lid) or between two
planes (stripline, `top` set). Strip 1 at 1 V, strip 2 at 0 V gives the Maxwell capacitance
entries C11, C12 from the discrete flux (Gauss) around each strip; the same solve with air gives
C11_0, C12_0, and L = C0^-1 / c^2. Then (Bogatin 2009 ch. 10)
    Kb = (Cm/C + Lm/L) / 4,   Cm/C = -C12/C11,   Lm/L = -C12_0/C11_0,
the saturated near-end noise as a fraction of the aggressor swing. The board's coupled length
enters through the same factor min(1, L / Lsat) the T2 screen uses.
"""

from __future__ import annotations

import math
import time
from dataclasses import dataclass

ETA0 = 376.730313668  # ohm, free-space wave impedance
NEXT_SOURCE = "Bogatin, Signal and Power Integrity - Simplified, 2nd ed., 2009, ch. 10 (Kb, near-end saturation)"


class SolveError(RuntimeError):
    pass


@dataclass(frozen=True)
class CoupledLine:
    """Two parallel equal strips; lengths in mm. `top` set: stripline with a plane that far
    above the strip top (same eps_r), else microstrip."""

    width: float
    gap: float  # edge to edge
    height: float  # dielectric between the strips and the plane below
    eps_r: float
    copper: float = 0.035
    top: float | None = None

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


@dataclass(frozen=True)
class _Grid:
    nx: int  # nodes across (y)
    nz: int  # nodes up
    d: float
    eps: list[float]  # per cell, (nx-1) * (nz-1), row-major by z
    fixed: list[int]  # per node: -1 free, 0 ground, 1 strip 1, 2 strip 2


def _grid(cl: CoupledLine, cells: int, air: bool) -> _Grid:
    base = min(cl.width, cl.gap, cl.height, cl.top or cl.height)
    if cl.copper > 0:
        base = min(base, 5 * cl.copper)  # the copper spans >= 2 cells at the coarse level
    d = base / cells
    above = cl.top if cl.top is not None else 8 * cl.height  # microstrip: grounded lid far above
    side = 8 * cl.height
    half = cl.pitch / 2 + cl.width / 2 + side
    nx = 2 * round(half / d) + 1
    zt = cl.height + cl.copper
    nz = round((zt + above) / d) + 1
    x0 = -(nx // 2) * d
    eps: list[float] = []
    er = 1.0 if air else cl.eps_r
    for k in range(nz - 1):
        zc = (k + 0.5) * d
        e = er if (cl.top is not None or zc < cl.height) else 1.0
        eps.extend([e] * (nx - 1))
    fixed = [-1] * (nx * nz)
    for i in range(nx):
        fixed[i] = 0
        fixed[(nz - 1) * nx + i] = 0
    for k in range(nz):
        fixed[k * nx] = 0
        fixed[k * nx + nx - 1] = 0
    kz0 = round(cl.height / d)
    kz1 = max(kz0, round(zt / d))
    p2, w2 = cl.pitch / 2, cl.width / 2
    for strip, yc in ((1, -p2), (2, p2)):
        i0 = round((yc - w2 - x0) / d)
        i1 = round((yc + w2 - x0) / d)
        for k in range(kz0, kz1 + 1):
            for i in range(i0, i1 + 1):
                fixed[k * nx + i] = strip
    return _Grid(nx, nz, d, eps, fixed)


def _edges(g: _Grid) -> list[tuple[int, int, float]]:
    """(node a, node b, edge permittivity) for every grid edge; an edge's permittivity is the
    mean of the (one or two) cells it borders."""
    nx, nz, eps = g.nx, g.nz, g.eps
    out: list[tuple[int, int, float]] = []

    def cell(i: int, k: int) -> float | None:
        if 0 <= i < nx - 1 and 0 <= k < nz - 1:
            return eps[k * (nx - 1) + i]
        return None

    for k in range(nz):
        for i in range(nx):
            n = k * nx + i
            if i + 1 < nx:
                cs = [c for c in (cell(i, k - 1), cell(i, k)) if c is not None]
                out.append((n, n + 1, sum(cs) / len(cs)))
            if k + 1 < nz:
                cs = [c for c in (cell(i - 1, k), cell(i, k)) if c is not None]
                out.append((n, n + nx, sum(cs) / len(cs)))
    return out


def _solve(g: _Grid, tol: float, max_iter: int) -> tuple[float, float]:
    """Laplace with strip 1 at 1 V, strip 2 and planes at 0 V; returns (Q1, Q2) / eps0."""
    n_nodes = g.nx * g.nz
    phi = [1.0 if f == 1 else 0.0 for f in g.fixed]
    edges = _edges(g)
    nbr: list[list[tuple[int, float]]] = [[] for _ in range(n_nodes)]
    for a, b, e in edges:
        nbr[a].append((b, e))
        nbr[b].append((a, e))
    free = [n for n in range(n_nodes) if g.fixed[n] < 0]
    red = [n for n in free if ((n % g.nx) + (n // g.nx)) % 2 == 0]
    black = [n for n in free if ((n % g.nx) + (n // g.nx)) % 2 == 1]
    weights = [(n, nbr[n], sum(e for _, e in nbr[n])) for n in range(n_nodes)]
    sweep = [[weights[n] for n in red], [weights[n] for n in black]]
    omega = 2 / (1 + math.sin(math.pi / max(g.nx, g.nz)))
    for _ in range(max_iter):
        change = 0.0
        for colour in sweep:
            for n, nb, total in colour:
                new = sum(phi[m] * e for m, e in nb) / total
                delta = omega * (new - phi[n])
                phi[n] += delta
                if abs(delta) > change:
                    change = abs(delta)
        if change < tol:
            break
    else:
        raise SolveError(f"Laplace solve did not converge in {max_iter} sweeps")
    q = [0.0, 0.0, 0.0]
    for a, b, e in edges:
        fa, fb = g.fixed[a], g.fixed[b]
        if fa > 0 and fb != fa:
            q[fa] += e * (phi[a] - phi[b])
        if fb > 0 and fa != fb:
            q[fb] += e * (phi[b] - phi[a])
    return q[1], q[2]


def solve_coupled(cl: CoupledLine, cells: int = 10, tol: float = 1e-7, max_iter: int = 20000) -> CoupledResult:
    """Capacitance entries of the cross-section with and without the dielectric. Stripline is
    homogeneous, so the air solve is the dielectric solve scaled by 1 / eps_r."""
    start = time.perf_counter()
    c11, c12 = _solve(_grid(cl, cells, air=False), tol, max_iter)
    if cl.top is not None:
        a11, a12 = c11 / cl.eps_r, c12 / cl.eps_r
    else:
        a11, a12 = _solve(_grid(cl, cells, air=True), tol, max_iter)
    return CoupledResult(c11, c12, a11, a12, time.perf_counter() - start)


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
