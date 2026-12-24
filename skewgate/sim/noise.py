# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Coupled noise of parallel pieces along a route: bound and 2D solve per cross-section (D-064, D-160, D-161).

Used by t2.crosstalk, which says how the pieces are found and what is on the high side.
"""

from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass, replace
from functools import lru_cache

import numpy as np

from skewgate.board.delay import StackupDelays
from skewgate.board.model import Board
from skewgate.sim.coupled import CoupledLine, SolveError, solve_extrapolated
from skewgate.sim.crosstalk_table import KB_TABLE, S_H, W_H
from skewgate.sim.microstrip import OuterSection, pair_kb

KB_MAX = max(v for rows in KB_TABLE.values() for row in rows for v in row)  # largest cell value
S_OVER_H_RANGE = (S_H[0], S_H[-1])  # calibrated edge gap range; S/H above it uses the bound at its end
W_OVER_H_RANGE = (W_H[0], W_H[-1])  # calibrated trace width range


def _cell(grid: tuple[float, ...], x: float) -> int:
    for i in range(len(grid) - 2):
        if x <= grid[i + 1]:
            return i
    return len(grid) - 2


def kb_bound(outer: bool, w_h: float, s_h: float) -> float:
    """Calibrated Kb * (1 + (S/H)^2) bound for a same-layer pair inside the grid (D-078)."""
    return KB_TABLE["microstrip" if outer else "stripline"][_cell(W_H, w_h)][_cell(S_H, s_h)]


def in_range(d: float, h: float, width: float, dz: float) -> bool:
    """Same-layer piece inside the calibration grid (D-064)."""
    if dz > 0 or h <= 0 or width <= 0:
        return False
    return (d - width) / h >= S_OVER_H_RANGE[0] and W_OVER_H_RANGE[0] <= width / h <= W_OVER_H_RANGE[1]


def piece_bound(d: float, h: float, width: float, dz: float, outer: bool) -> float:
    """Saturated coupling (fraction of the swing) at center distance d."""
    if h <= 0:
        return 1.0
    if in_range(d, h, width, dz):
        s_h = min((d - width) / h, S_OVER_H_RANGE[1])
        return kb_bound(outer, width / h, s_h) / (1.0 + s_h**2)
    return 1.0 / (1.0 + (d / h) ** 2)


type Arrival = tuple[tuple[tuple[float, float] | None, ...], ...]


@dataclass(frozen=True)
class Piece:
    """One parallel overlap of a victim and an aggressor track."""

    length: float
    d: float
    h: float
    at: tuple[float, float, str]
    width: float
    dz: float
    agg_layer: str
    offset: float
    outer: bool
    track: int = 0  # victim track, by index in board.segments
    start: float = 0.0  # where on it the piece begins, mm
    lsat: float = math.inf
    # arrival[driver pad of the aggressor][pad of the victim]: time of its noise there (ps, half of the round
    # trip) for both ends of the piece, or None where the noise runs away from that pad; None = not known
    arrival: Arrival | None = None

    @property
    def bound(self) -> float:
        return piece_bound(self.d, self.h, self.width, self.dz, self.outer)


def strongest_window(masses: list[tuple[float, float, float]], window: float) -> tuple[float, float]:
    """(largest sum of masses inside a window, its start); a mass (m, u0, u1) is spread evenly over
    u0..u1. The sum is piecewise linear in the start, so its maximum lies where an end of the
    window meets an end of a mass."""
    lo, hi = min(m[1] for m in masses), max(m[2] for m in masses)
    if hi - lo <= window:
        return math.fsum(m[0] for m in masses), lo
    m, a, b = np.array(masses).T
    starts = np.unique(np.concatenate((a, b, a - window, b - window)))
    at = starts[:, None]
    width = b - a
    point = width <= 1e-9
    share = np.maximum(0.0, np.minimum(b, at + window) - np.maximum(a, at)) / np.where(point, 1.0, width)
    share = np.where(point, (at - 1e-9 <= a) & (a <= at + window + 1e-9), share)
    best = (0.0, lo)
    for start, total in zip(starts.tolist(), (share @ m).tolist(), strict=True):
        if total > best[0] + 1e-12:
            best = (total, start)
    return best


def add_up(pieces: Sequence[Piece], values: Sequence[float], rise_ps: float) -> tuple[float, list[int]]:
    """(noise as a fraction of the swing, indices of the pieces that decide it) with `values` as the
    saturated coupling of each piece: its bound in the screen, the solved Kb in tier 3 (D-160, D-161)."""
    masses = [v * p.length / p.lsat for v, p in zip(values, pieces, strict=True)]
    everything = list(range(len(pieces)))
    side_by_side = 0.0  # largest sum of values at one point of the victim
    for p in pieces:
        here = p.start + 1e-6
        level = math.fsum(
            v
            for v, q in zip(values, pieces, strict=True)
            if q.track == p.track and q.start <= here < q.start + q.length
        )
        side_by_side = max(side_by_side, level)
    one_place = min(1.0, math.fsum(masses), side_by_side)
    known = [p.arrival for p in pieces if p.arrival is not None]
    if len(known) < len(pieces):
        return one_place, everything

    def strongest(at: dict[int, tuple[float, float]]) -> tuple[float, list[int]]:
        if not at:
            return 0.0, []
        total, start = strongest_window([(masses[i], lo, hi) for i, (lo, hi) in at.items()], rise_ps / 2)
        return total, [i for i, (lo, hi) in at.items() if lo < start + rise_ps / 2 and hi > start]

    drivers, ends = len(known[0]), len(known[0][0])
    mirrored = drivers == ends == 2  # two pads each: every choice gives the same two sums
    noise = -1.0
    deciding: list[int] = []
    for driver in range(1 if mirrored else drivers):
        to = [{i: t for i, a in enumerate(known) if (t := a[driver][end]) is not None} for end in range(ends)]
        for end in range(1 if mirrored else ends):
            here, first = strongest(to[end])
            for other in range(ends):
                if other == end:
                    continue
                there, second = strongest({i: t for i, t in to[other].items() if i not in to[end]})
                if here + there > noise + 1e-12:
                    noise, deciding = here + there, first + second
    return min(one_place, noise), sorted(deciding) or everything


def cross_section(board: Board, delays: StackupDelays, layer: str, width: float, gap: float) -> CoupledLine | None:
    """Two equal strips on one layer; None for touching edges or no dielectric data."""
    if gap <= 0 or width <= 0:
        return None
    cu = {la.name: la.thickness for la in (board.stackup.layers if board.stackup else ())}
    copper = cu.get(layer) or 0.035
    below, above = delays.dielectric_sides(layer)
    if below and above:
        er = (below[0] * below[1] + above[0] * above[1]) / (below[0] + above[0])
        return CoupledLine(width, gap, below[0], er, copper, top=above[0])
    side = below or above
    if side is None:
        return None
    return CoupledLine(width, gap, side[0], side[1], copper)


GAP_STEP_MM = 0.005  # gaps are rounded down to this step, so nearly equal pieces share one solve


BROADSIDE_STEP_MM = 0.05  # sideways gaps of strips on two layers: a gap near zero would set the solver's cell size


def _gap(offset: float, width: float, broadside: bool = False) -> float:
    """Edge gap rounded down (closer: more coupling); negative for overlapping broadside strips."""
    gap = offset - width
    step = BROADSIDE_STEP_MM if broadside and gap > 0 else GAP_STEP_MM
    down = round(math.floor((gap + 1e-6) / step) * step, 6)
    if broadside:
        return max(down, -width)
    return down if gap <= 0 or down > 0 else gap


def _masked(line: CoupledLine, delays: StackupDelays, layer: str) -> CoupledLine:
    mask = delays.solder_mask(layer)
    if mask is None or not (mask.thickness and mask.epsilon_r):
        return line
    return replace(line, mask=mask.thickness, mask_eps_r=mask.epsilon_r)


def piece_line(board: Board, delays: StackupDelays, c: Piece) -> CoupledLine | None:
    """Cross-section of one parallel piece; None for touching edges, a two-layer
    broadside pair or a stackup without dielectric data. An inner layer becomes a stripline with
    the thickness-weighted eps_r of the dielectrics involved; an adjacent-layer pair becomes a
    broadside stripline (strip 1 on the lower layer) or, with one strip on an outer layer, a
    broadside microstrip (strip 1 on the inner layer)."""
    layer = c.at[2]
    if c.width <= 0:
        return None
    cu = {la.name: la.thickness for la in (board.stackup.layers if board.stackup else ())}
    copper = cu.get(layer) or 0.035
    if c.dz > 0 and c.agg_layer:
        order = list(board.copper_layers)
        upper, lower = sorted((layer, c.agg_layer), key=order.index)
        below, sep = delays.dielectric_sides(lower)
        _, above = delays.dielectric_sides(upper)
        if sep is None:
            return None
        if below is not None and above is not None:
            parts = (below, sep, above)
            top: float | None = above[0]
        elif below is not None or above is not None:
            # outer-layer pair: strip 1 is the inner one over its plane (the stackup is mirrored
            # for a B.Cu strip), strip 2 sits on `sep` with air above (phase-10/02)
            inner = below if below is not None else above
            assert inner is not None
            below, parts, top = inner, (inner, sep), None
        else:
            return None
        er = sum(h * e for h, e in parts) / sum(h for h, _ in parts)
        gap = _gap(c.offset, c.width, broadside=True)
        line = CoupledLine(c.width, gap, below[0], er, copper, top=top, sep=sep[0])
        outer = {layer, c.agg_layer} & {order[0], order[-1]}
        return line if top is not None or not outer else _masked(line, delays, outer.pop())
    side = cross_section(board, delays, layer, c.width, _gap(c.d, c.width))
    return side if side is None or side.top is not None else _masked(side, delays, layer)


@dataclass(frozen=True)
class CrosstalkPart:
    """One aggressor of a crosstalk section: its parallel pieces and the cross-section of each
    (None: no solver input, the piece keeps its tier-2 bound)."""

    aggressor: str
    rise_ps: float
    pieces: tuple[Piece, ...]
    lines: tuple[CoupledLine | None, ...]


@lru_cache(maxsize=1024)
def _kb(cl: CoupledLine) -> float:
    """Kb of a cross-section, outer strips under their solder mask (D-193, D-208); summed victims share
    aggressor cross-sections (D-085)."""
    if cl.mask > 0 and cl.sep is None:
        return pair_kb(OuterSection(cl.width, cl.height, cl.eps_r, cl.copper, cl.gap, cl.mask, cl.mask_eps_r))
    return solve_extrapolated(cl).kb


OPEN_SHARE = 0.05  # pieces that together add less than this share of the noise keep their tier-2 bound


@dataclass(frozen=True)
class SolvedPart:
    """Coupled noise of one aggressor along the route."""

    noise: float  # fraction of the swing
    solved: int  # cross-sections solved
    kb: float  # largest solved Kb
    bound_share: float  # share of the noise that still rests on tier-2 bounds


def solve_part(part: CrosstalkPart) -> SolvedPart:
    """The tier-2 sum along the route (D-160) with solved Kb in place of the bounds (D-161).

    Starts from the bounds and solves the heaviest unsolved cross-section of the deciding stretch until
    what is left there is small. An unsolved piece keeps its bound, so the result stays on the high side
    wherever the bounds are above the solve.
    """
    values = [p.bound for p in part.pieces]
    kbs: dict[CoupledLine, float] = {}
    failed: set[CoupledLine] = set()  # no solve on this geometry: the bound stays
    while True:
        noise, deciding = add_up(part.pieces, values, part.rise_ps)
        weight: dict[CoupledLine | None, float] = {}
        for i in deciding:
            line, p = part.lines[i], part.pieces[i]
            if line not in kbs:
                weight[line] = weight.get(line, 0.0) + values[i] * p.length / p.lsat
        todo = {line: w for line, w in weight.items() if line is not None and line not in failed}
        if not todo or sum(todo.values()) <= OPEN_SHARE * noise:
            share = min(1.0, sum(weight.values()) / noise) if noise > 0 else 0.0
            return SolvedPart(noise, len(kbs), max(kbs.values(), default=0.0), share)
        line = max(todo, key=lambda k: (todo[k], repr(k)))
        try:
            kbs[line] = _kb(line)
        except SolveError:
            failed.add(line)
            continue
        values = [kbs[line] if own == line else v for own, v in zip(part.lines, values, strict=True)]
