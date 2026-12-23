# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Coupled-line cross-section solve: crosstalk coefficients of two parallel traces (D-060).

A 2D electrostatic finite-difference solve of the cross-section (own code, pure Python): two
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


@dataclass(frozen=True)
class _Grid:
    nx: int  # nodes across (y)
    nz: int  # nodes up
    d: float
    eps: list[float]  # per cell, (nx-1) * (nz-1), row-major by z
    fixed: list[int]  # per node: -1 free, 0 ground, 1 strip 1, 2 strip 2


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
    eps: list[float] = []
    er = 1.0 if air else cl.eps_r
    surface = cl.height if cl.sep is None else z2  # microstrip: top of the dielectric
    for k in range(nz - 1):
        zc = (k + 0.5) * d
        e = er if (cl.top is not None or zc < surface) else 1.0
        eps.extend([e] * (nx - 1))
    fixed = [-1] * (nx * nz)
    for i in range(nx):
        fixed[i] = 0
        fixed[(nz - 1) * nx + i] = 0
    for k in range(nz):
        fixed[k * nx] = 0
        fixed[k * nx + nx - 1] = 0
    p2, w2 = cl.pitch / 2, cl.width / 2
    for strip, yc, zb in ((1, -p2, cl.height), (2, p2, z2)):
        kz0 = round(zb / d)
        kz1 = max(kz0, round((zb + cl.copper) / d))
        i0 = round((yc - w2 - x0) / d)
        i1 = round((yc + w2 - x0) / d)
        for k in range(kz0, kz1 + 1):
            for i in range(i0, i1 + 1):
                fixed[k * nx + i] = strip
    return _Grid(nx, nz, d, eps, fixed)


def _solve(g: _Grid, tol: float, max_iter: int) -> tuple[float, float]:
    """Laplace with strip 1 at 1 V, strip 2 and planes at 0 V by red-black SOR (numpy);
    returns (Q1, Q2) / eps0 from the discrete flux on the edges leaving each strip. An edge's
    permittivity is the mean of the (one or two) cells it borders."""
    nx, nz = g.nx, g.nz
    eps = np.asarray(g.eps, dtype=np.float64).reshape(nz - 1, nx - 1)
    fixed = np.asarray(g.fixed, dtype=np.int8).reshape(nz, nx)
    pad = np.pad(eps, 1, mode="edge")  # cells outside the domain mirror the edge cells
    ex = (pad[:-1, 1:-1] + pad[1:, 1:-1]) / 2  # horizontal edges (nz, nx-1): cells below/above
    ez = (pad[1:-1, :-1] + pad[1:-1, 1:]) / 2  # vertical edges (nz-1, nx): cells left/right
    phi = np.where(fixed == 1, 1.0, 0.0)
    w_l = np.zeros((nz, nx))
    w_r = np.zeros((nz, nx))
    w_d = np.zeros((nz, nx))
    w_u = np.zeros((nz, nx))
    w_l[:, 1:] = ex
    w_r[:, :-1] = ex
    w_d[1:, :] = ez
    w_u[:-1, :] = ez
    total = w_l + w_r + w_d + w_u
    free = fixed < 0
    parity = np.add.outer(np.arange(nz), np.arange(nx)) % 2
    masks = [free & (parity == 0), free & (parity == 1)]
    omega = 2 / (1 + math.sin(math.pi / max(nx, nz)))
    for _ in range(max_iter):
        change = 0.0
        for m in masks:
            acc = np.zeros((nz, nx))
            acc[:, 1:] += w_l[:, 1:] * phi[:, :-1]
            acc[:, :-1] += w_r[:, :-1] * phi[:, 1:]
            acc[1:, :] += w_d[1:, :] * phi[:-1, :]
            acc[:-1, :] += w_u[:-1, :] * phi[1:, :]
            delta = np.where(m, omega * (acc / np.where(total > 0, total, 1.0) - phi), 0.0)
            phi += delta
            change = max(change, float(np.abs(delta).max()))
        if change < tol:
            break
    else:
        raise SolveError(f"Laplace solve did not converge in {max_iter} sweeps")
    q = [0.0, 0.0, 0.0]
    for strip in (1, 2):
        on = fixed == strip
        # horizontal edges (k, i)-(k, i+1) and vertical edges (k, i)-(k+1, i) leaving the strip
        a, b = on[:, :-1], on[:, 1:]
        dh = phi[:, :-1] - phi[:, 1:]
        q[strip] += float((ex * dh)[a & ~b].sum() - (ex * dh)[b & ~a].sum())
        a, b = on[:-1, :], on[1:, :]
        dv = phi[:-1, :] - phi[1:, :]
        q[strip] += float((ez * dv)[a & ~b].sum() - (ez * dv)[b & ~a].sum())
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
