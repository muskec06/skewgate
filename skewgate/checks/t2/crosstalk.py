# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Check t2.crosstalk: closed-form upper-bound screen of coupled noise.

Same-layer pairs (calibrated, D-064, per cell D-078): estimate = K * KB / (1 + (S/H)^2), with
- S: edge gap of the two traces, H: height of the victim above its nearest copper layer,
- KB: from KB_TABLE (crosstalk_table.py) for the victim's kind (outer layer: microstrip, else
  stripline) and the grid cell of w/H and S/H: the largest Kb * (1 + (S/H)^2) of the 2D
  coupled-line solve (D-060) on the cell's corners + 15 % (evals/crosstalk_calibration.json);
- K = min(1, coupled length / saturation length), saturation length = rise_time * v / 2, v the
  speed of the victim trace alone, solved with the solder mask on outer layers (D-156).
Adjacent-layer pairs and pairs outside the calibrated range keep the uncalibrated bound
K / (1 + (D/H)^2), D = center-to-center distance including the layer distance (D-032).
Several aggressors (phase-14/02, D-085): per victim the two largest same-layer estimates (on
either side; a near and a far neighbour on one side also count) plus the largest adjacent-layer
one are summed; a victim whose sum is over the limit while no single pair is gets one finding
`victim <- a + b (+ c)`. The parts may lie at different places along the route, so the sum is a
conservative screening value.
Sources: H. Johnson, M. Graham, "High-Speed Digital Design", Prentice Hall, 1993, ch. 5
(K/(1+(D/H)^2)); E. Bogatin, "Signal and Power Integrity - Simplified", 2nd ed., 2009,
ch. 10 (Kb, near-end saturation length). This is a screen, not a simulation.
"""

from __future__ import annotations

import fnmatch
import math
from collections import defaultdict
from dataclasses import dataclass

from skewgate.board.model import Board, Segment
from skewgate.checks.registry import CheckResult, SkipCheck, check
from skewgate.checks.t1.spacing import parallel_overlap
from skewgate.checks.t2.crosstalk_table import KB_TABLE, S_H, W_H
from skewgate.constraints.model import Constraints
from skewgate.constraints.pairs import same_pair
from skewgate.constraints.schema import Group
from skewgate.report import methods
from skewgate.report.model import Finding, Severity
from skewgate.sim.outer_speed import SolvedDelays

SOURCE = (
    "Johnson & Graham 1993 ch. 5, K/(1+(D/H)^2) with K = min(1, L/Lsat); Bogatin 2009 ch. 10; "
    "same-layer bound calibrated on the 2D solve (D-064, evals/crosstalk_calibration.json)"
)
KB_MAX = max(v for rows in KB_TABLE.values() for row in rows for v in row)  # largest cell value
S_OVER_H_RANGE = (S_H[0], S_H[-1])  # calibrated edge gap range; S/H above it uses the bound at its end
W_OVER_H_RANGE = (W_H[0], W_H[-1])  # calibrated trace width range
D_OVER_H_MAX = 10.0  # beyond this the estimate is under 1 %
CELL_MM = 2.0


@dataclass
class Coupling:
    victim: str
    aggressor: str
    group: str
    length: float = 0.0
    d_min: float = math.inf
    h: float = 0.0
    at: tuple[float, float, str] = (0.0, 0.0, "")
    lsat: float = math.inf
    width: float = 0.0  # victim width at the closest point
    dz: float = 0.0  # vertical offset at the closest point (0: same layer)
    agg_layer: str = ""  # aggressor layer at the closest point
    offset: float = 0.0  # horizontal center distance at the closest point
    outer: bool = False  # victim on an outer layer (microstrip table)

    @property
    def calibrated(self) -> bool:
        """Same-layer pair inside the calibration grid (D-064)."""
        if self.dz > 0 or self.h <= 0 or self.width <= 0:
            return False
        s_h = (self.d_min - self.width) / self.h
        w_h = self.width / self.h
        return s_h >= S_OVER_H_RANGE[0] and W_OVER_H_RANGE[0] <= w_h <= W_OVER_H_RANGE[1]

    @property
    def estimate_pct(self) -> float:
        k = min(1.0, self.length / self.lsat) if self.lsat > 0 else 1.0
        if self.h <= 0:
            return 100.0 * k
        if self.calibrated:
            s_h = min((self.d_min - self.width) / self.h, S_OVER_H_RANGE[1])
            return 100.0 * k * kb_bound(self.outer, self.width / self.h, s_h) / (1.0 + s_h**2)
        return 100.0 * k / (1.0 + (self.d_min / self.h) ** 2)


def _cell(grid: tuple[float, ...], x: float) -> int:
    for i in range(len(grid) - 2):
        if x <= grid[i + 1]:
            return i
    return len(grid) - 2


def kb_bound(outer: bool, w_h: float, s_h: float) -> float:
    """Calibrated Kb * (1 + (S/H)^2) bound for a same-layer pair inside the grid (D-078)."""
    return KB_TABLE["microstrip" if outer else "stripline"][_cell(W_H, w_h)][_cell(S_H, s_h)]


def _height(board: Board, delays: SolvedDelays, layer: str) -> float | None:
    copper = list(board.copper_layers)
    i = copper.index(layer)
    hs = [delays.via_length(layer, copper[j]) for j in (i - 1, i + 1) if 0 <= j < len(copper)]
    known = [h for h in hs if h is not None]
    return min(known) if known else None


def crosstalk_pairs(board: Board, constraints: Constraints) -> list[Coupling]:
    """Victim/aggressor couplings for every group with a rise time, worst first."""
    return _screen(board, constraints)[0]


def _screen(board: Board, constraints: Constraints) -> tuple[list[Coupling], str | None]:
    """The couplings, and where the outer-layer speeds behind their saturation lengths come from."""
    groups = [g for g in constraints.spec.groups if g.rise_time is not None]
    if not groups:
        raise SkipCheck(
            "no group has rise_time and max_crosstalk (needs a cited edge rate and noise limit, docs/constraints.md)"
        )
    delays = SolvedDelays(board, constraints.spec.solder_mask)
    copper = list(board.copper_layers)
    segs = [s for s in board.segments if s.net and s.layer in copper]
    heights = {la: _height(board, delays, la) for la in copper}
    reach = D_OVER_H_MAX * max((h for h in heights.values() if h), default=1.0)
    cell = max(CELL_MM, reach)  # a pair closer than `reach` always shares a cell
    grid: dict[tuple[int, int], list[int]] = defaultdict(list)
    for i, s in enumerate(segs):
        x0, x1 = sorted((s.start.x, s.end.x))
        y0, y1 = sorted((s.start.y, s.end.y))
        for cx in range(math.floor(x0 / cell), math.floor(x1 / cell) + 2):
            for cy in range(math.floor(y0 / cell), math.floor(y1 / cell) + 2):
                grid[(cx, cy)].append(i)
    victim_group: dict[str, Group] = {}
    for g in groups:
        for n in board.nets:
            if n.name not in victim_group and any(fnmatch.fnmatchcase(n.name, p) for p in g.nets):
                victim_group[n.name] = g
    seen: set[tuple[int, int]] = set()
    out: dict[tuple[str, str], Coupling] = {}
    for bucket in grid.values():
        for x, i in enumerate(bucket):
            for j in bucket[x + 1 :]:
                key = (min(i, j), max(i, j))
                if key in seen:
                    continue
                seen.add(key)
                a, b = segs[key[0]], segs[key[1]]
                assert a.net is not None and b.net is not None
                if a.net == b.net or same_pair(a.net, b.net):
                    continue
                if abs(copper.index(a.layer) - copper.index(b.layer)) > 1:
                    continue
                for victim, aggressor in ((a, b), (b, a)):
                    assert victim.net is not None and aggressor.net is not None
                    g = victim_group.get(victim.net)
                    if g is not None:
                        _add(out, g, victim, aggressor, board, delays, heights)
    return sorted(out.values(), key=lambda c: (-c.estimate_pct, c.victim, c.aggressor)), delays.sources()


def _add(
    out: dict[tuple[str, str], Coupling],
    g: Group,
    victim: Segment,
    aggressor: Segment,
    board: Board,
    delays: SolvedDelays,
    heights: dict[str, float | None],
) -> None:
    over = parallel_overlap(victim, aggressor)
    h = heights.get(victim.layer)
    if over is None or not h:
        return
    length, dist, (mx, my) = over
    dz = 0.0 if victim.layer == aggressor.layer else (delays.via_length(victim.layer, aggressor.layer) or 0.0)
    d = math.hypot(dist, dz)
    if d > D_OVER_H_MAX * h:
        return
    assert victim.net is not None and aggressor.net is not None and g.rise_time is not None
    c = out.setdefault((victim.net, aggressor.net), Coupling(victim.net, aggressor.net, g.name))
    c.length += length
    per_mm = delays.line_ps_per_mm(victim.layer, victim.width)
    if per_mm:
        c.lsat = min(c.lsat, g.rise_time.value / per_mm / 2)
    if d < c.d_min:
        c.d_min, c.h, c.at = d, h, (mx, my, victim.layer)
        c.width, c.dz, c.agg_layer, c.offset = victim.width, dz, aggressor.layer, dist
        c.outer = delays.is_outer(victim.layer)


SUM_SAME_LAYER = 2  # aggressors on the victim's layer that count (the side is not checked: conservative)
SUM_BROADSIDE = 1  # adjacent-layer aggressors that count


def sum_parts(pairs: list[Coupling]) -> dict[str, list[Coupling]]:
    """Per victim the couplings whose estimates are summed (D-085), largest first; `pairs` in
    crosstalk_pairs order."""
    out: dict[str, list[Coupling]] = defaultdict(list)
    same: dict[str, int] = defaultdict(int)
    side: dict[str, int] = defaultdict(int)
    for c in pairs:
        if c.dz > 0:
            if side[c.victim] < SUM_BROADSIDE:
                side[c.victim] += 1
                out[c.victim].append(c)
        elif same[c.victim] < SUM_SAME_LAYER:
            same[c.victim] += 1
            out[c.victim].append(c)
    return {v: sorted(ps, key=lambda c: (-c.estimate_pct, c.aggressor)) for v, ps in sorted(out.items())}


@check("t2.crosstalk", 2)
def crosstalk(board: Board, constraints: Constraints) -> CheckResult:
    pairs, speeds = _screen(board, constraints)
    limits = {g.name: g for g in constraints.spec.groups}
    findings: list[Finding] = []
    flagged: set[str] = set()  # victims with a single pair over the limit
    for c in pairs:
        g = limits[c.group]
        assert g.max_crosstalk is not None and g.rise_time is not None
        est = c.estimate_pct
        if est <= g.max_crosstalk.value + 1e-9:
            continue
        flagged.add(c.victim)
        findings.append(
            Finding(
                rule_id="t2.crosstalk",
                method=methods.CROSSTALK_SCREEN,
                tier=2,
                severity=Severity.WARNING,
                subject=f"{c.victim} <- {c.aggressor}",
                x=round(c.at[0], 3),
                y=round(c.at[1], 3),
                layer=c.at[2],
                measured=round(est, 2),
                limit=g.max_crosstalk.value,
                unit="pct",
                source=f"{g.max_crosstalk.source}; estimate: {SOURCE}",
                message=(
                    f"group {g.name}: upper-bound screen {est:.1f} % (D {c.d_min:.3f} mm, H {c.h:.3f} mm, "
                    f"coupled {c.length:.2f} mm, Lsat {c.lsat:.2f} mm at {g.rise_time.given}); not a simulation"
                ),
            )
        )
    for victim, parts in sum_parts(pairs).items():
        if len(parts) < 2 or victim in flagged:
            continue
        g = limits[parts[0].group]
        assert g.max_crosstalk is not None
        total = sum(c.estimate_pct for c in parts)
        if total <= g.max_crosstalk.value + 1e-9:
            continue
        c0 = parts[0]
        listing = ", ".join(f"{c.aggressor} {c.estimate_pct:.1f} % ({c.at[2]})" for c in parts)
        findings.append(
            Finding(
                rule_id="t2.crosstalk",
                method=methods.CROSSTALK_SCREEN,
                tier=2,
                severity=Severity.WARNING,
                subject=f"{victim} <- " + " + ".join(c.aggressor for c in parts),
                x=round(c0.at[0], 3),
                y=round(c0.at[1], 3),
                layer=c0.at[2],
                measured=round(total, 2),
                limit=g.max_crosstalk.value,
                unit="pct",
                source=f"{g.max_crosstalk.source}; estimate: {SOURCE}",
                message=(
                    f"group {g.name}: sum of the upper-bound screens of {len(parts)} aggressors {total:.1f} % "
                    f"({listing}); parts may lie at different places along the route (D-085); not a simulation"
                ),
            )
        )
    top = f"; worst {pairs[0].victim} <- {pairs[0].aggressor} {pairs[0].estimate_pct:.1f} %" if pairs else ""
    source = f"; {speeds}" if speeds else ""
    return CheckResult(findings, note=f"crosstalk screen: {len(pairs)} victim/aggressor pairs{top}{source}")
