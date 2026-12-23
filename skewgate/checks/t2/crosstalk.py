# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Check t2.crosstalk: closed-form upper-bound screen of coupled noise.

Same-layer pairs (calibrated, D-064, per cell D-078): bound of one parallel piece = KB / (1 + (S/H)^2), with
- S: edge gap of the two traces, H: height of the victim above its nearest copper layer,
- KB: from KB_TABLE (crosstalk_table.py) for the victim's kind (outer layer: microstrip, else
  stripline) and the grid cell of w/H and S/H: the largest Kb * (1 + (S/H)^2) of the 2D
  coupled-line solve (D-060) on the cell's corners + 15 % (evals/crosstalk_calibration.json).
Adjacent-layer pieces and pieces outside the calibrated range keep the uncalibrated bound
1 / (1 + (D/H)^2), D = center-to-center distance including the layer distance (D-032).

Along the route (D-160): each piece sends noise backwards on the victim, against the aggressor's own
direction there. With weak coupling the pieces add, and at the end they run to only those arriving within one
rise time overlap: noise = the largest sum, over a stretch of one rise time, of bound * piece length / Lsat
(Lsat = rise_time * v / 2, v the speed of the victim trace alone, solved with the solder mask on outer
layers, D-156). One gap over the whole length gives min(1, L / Lsat) * bound. Kept on the high side:
- arrival time = time along the aggressor plus time back along the victim (board/length.py route_times).
  Between two pads the pieces where the nets run the same way arrive at one end, the others at the other
  end; the two sums are added, though a matched line would not show them at one place;
- nets with three to eight pads (two ranks, fly-by; D-170): any pad of the aggressor may drive and any pad of
  the victim is looked at; the largest result counts. Noise of a branch that runs to the junction reaches the
  pads behind it in full (the junction passes about 2/3 on), at its own arrival time. What runs away from
  the pad is added from one other pad, as above, each piece once;
- times are known only on a route between pads. Otherwise (stubs, loops, a single pad) every piece of the
  pair counts as if in one place, up to the bounds that lie side by side at one point of the victim. No
  result is above that value.
Reflections at badly terminated ends are not in the screen.
Several aggressors (phase-14/02, D-085): per victim the two largest same-layer estimates (on
either side; a near and a far neighbour on one side also count) plus the largest adjacent-layer
one are summed; a victim whose sum is over the limit while no single pair is gets one finding
`victim <- a + b (+ c)`. Each part is the aggressor's own largest window: aggressors need not switch at
the same time, so noise from different places of the route can meet at the victim's end.
Sources: H. Johnson, M. Graham, "High-Speed Digital Design", Prentice Hall, 1993, ch. 5
(1/(1+(D/H)^2)); E. Bogatin, "Signal and Power Integrity - Simplified", 2nd ed., 2009,
ch. 10 (Kb, near-end saturation length). This is a screen, not a simulation.
"""

from __future__ import annotations

import fnmatch
import math
from collections import defaultdict
from collections.abc import Sequence
from dataclasses import dataclass, field

from skewgate.board.graph import net_items
from skewgate.board.length import signal_times
from skewgate.board.model import Board, Segment
from skewgate.checks.registry import CheckResult, SkipCheck, check
from skewgate.checks.t1.spacing import parallel_overlap
from skewgate.checks.t2.crosstalk_table import KB_TABLE, S_H, W_H
from skewgate.constraints.model import Constraints
from skewgate.constraints.pairs import complement
from skewgate.constraints.schema import Group
from skewgate.report import methods
from skewgate.report.model import Finding, Severity
from skewgate.sim.outer_speed import SolvedDelays

SOURCE = (
    "Johnson & Graham 1993 ch. 5, 1/(1+(D/H)^2) per piece, added up within one saturation length; "
    "Bogatin 2009 ch. 10; same-layer bound calibrated on the 2D solve (D-064, evals/crosstalk_calibration.json)"
)
KB_MAX = max(v for rows in KB_TABLE.values() for row in rows for v in row)  # largest cell value
S_OVER_H_RANGE = (S_H[0], S_H[-1])  # calibrated edge gap range; S/H above it uses the bound at its end
W_OVER_H_RANGE = (W_H[0], W_H[-1])  # calibrated trace width range
D_OVER_H_MAX = 10.0  # beyond this the estimate is under 1 %
CELL_MM = 2.0


def _in_range(d: float, h: float, width: float, dz: float) -> bool:
    """Same-layer piece inside the calibration grid (D-064)."""
    if dz > 0 or h <= 0 or width <= 0:
        return False
    return (d - width) / h >= S_OVER_H_RANGE[0] and W_OVER_H_RANGE[0] <= width / h <= W_OVER_H_RANGE[1]


def _bound(d: float, h: float, width: float, dz: float, outer: bool) -> float:
    """Saturated coupling (fraction of the swing) at center distance d."""
    if h <= 0:
        return 1.0
    if _in_range(d, h, width, dz):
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
        return _bound(self.d, self.h, self.width, self.dz, self.outer)


def strongest_window(masses: list[tuple[float, float, float]], window: float) -> tuple[float, float]:
    """(largest sum of masses inside a window, its start); a mass (m, u0, u1) is spread evenly over
    u0..u1. The sum is piecewise linear in the start, so its maximum lies where an end of the
    window meets an end of a mass."""
    lo, hi = min(m[1] for m in masses), max(m[2] for m in masses)
    if hi - lo <= window:
        return math.fsum(m[0] for m in masses), lo
    best = (0.0, lo)
    for start in sorted({x for _, a, b in masses for x in (a, b, a - window, b - window)}):
        total = 0.0
        for m, a, b in masses:
            if b - a <= 1e-9:
                total += m if start - 1e-9 <= a <= start + window + 1e-9 else 0.0
            else:
                total += m * max(0.0, min(b, start + window) - max(a, start)) / (b - a)
        if total > best[0] + 1e-12:
            best = (total, start)
    return best


@dataclass
class Coupling:
    """A victim/aggressor pair. The geometry fields are those of the strongest piece of the deciding window."""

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
    noise: float | None = None  # fraction of the swing, added up along the route (D-160)
    pieces: list[Piece] = field(default_factory=list[Piece])
    rise_ps: float = 0.0
    strongest: Piece | None = None  # the piece behind the geometry fields

    @property
    def calibrated(self) -> bool:
        """Same-layer pair inside the calibration grid (D-064)."""
        return _in_range(self.d_min, self.h, self.width, self.dz)

    @property
    def estimate_pct(self) -> float:
        if self.noise is not None:
            return 100.0 * self.noise
        k = min(1.0, self.length / self.lsat) if self.lsat > 0 else 1.0
        return 100.0 * k * _bound(self.d_min, self.h, self.width, self.dz, self.outer)

    def settle(self, rise_ps: float) -> None:
        """Add up the pieces: `noise` and the geometry of the strongest piece that decides it."""
        bounds = [p.bound for p in self.pieces]
        self.rise_ps = rise_ps
        self.noise, deciding = add_up(self.pieces, bounds, rise_ps)
        top = max((self.pieces[i] for i in deciding), key=lambda p: (p.bound, -p.d, p.length))
        self.d_min, self.h, self.at, self.width = top.d, top.h, top.at, top.width
        self.dz, self.agg_layer, self.offset, self.outer = top.dz, top.agg_layer, top.offset, top.outer
        self.strongest = top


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


def _box_gap(a: Segment, b: Segment) -> float:
    """Distance of the segments' boxes along x or y, the larger; never above their real distance."""
    dx = max(min(a.start.x, a.end.x) - max(b.start.x, b.end.x), min(b.start.x, b.end.x) - max(a.start.x, a.end.x))
    dy = max(min(a.start.y, a.end.y) - max(b.start.y, b.end.y), min(b.start.y, b.end.y) - max(a.start.y, a.end.y))
    return max(dx, dy)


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
    indexed = [(i, s) for i, s in enumerate(board.segments) if s.net and s.layer in copper]
    segs = [s for _, s in indexed]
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
    limits_of = {g.name: g for g in groups}
    victim_group: dict[str, Group] = {}
    for g in groups:
        for n in board.nets:
            if n.name not in victim_group and any(fnmatch.fnmatchcase(n.name, p) for p in g.nets):
                victim_group[n.name] = g
    # one signal under several net names (D-177): all its nets are judged, under the name the group gives
    chains = board.tie_chains()
    name = {n.name: n.name for n in board.nets}
    for chain in sorted(set(chains.values())):
        shown = next((n for n in chain if n in victim_group), chain[0])
        for n in chain:
            name[n] = shown
            if shown in victim_group:
                victim_group.setdefault(n, victim_group[shown])
    pairs = {(name[a], name[b]) for a in name for b in (complement(a),) if b in name}
    pairs |= {(b, a) for a, b in pairs}
    judged = [s.net in victim_group for s in segs]
    level = [copper.index(s.layer) for s in segs]
    seen: set[tuple[int, int]] = set()
    out: dict[tuple[str, str], Coupling] = {}
    routes = _Routes(board, delays, chains)
    for bucket in grid.values():
        for x, i in enumerate(bucket):
            for j in bucket[x + 1 :]:
                if not (judged[i] or judged[j]) or abs(level[i] - level[j]) > 1:  # the cheap tests first
                    continue
                if _box_gap(segs[i], segs[j]) > 2 * reach:  # far beyond what _add keeps
                    continue
                key = (min(i, j), max(i, j))
                if key in seen:
                    continue
                seen.add(key)
                a, b = segs[key[0]], segs[key[1]]
                assert a.net is not None and b.net is not None
                if name[a.net] == name[b.net] or (name[a.net], name[b.net]) in pairs:
                    continue
                ia, ib = indexed[key[0]][0], indexed[key[1]][0]
                for victim, aggressor, iv, ig in ((a, b, ia, ib), (b, a, ib, ia)):
                    assert victim.net is not None and aggressor.net is not None
                    g = victim_group.get(victim.net)
                    if g is not None:
                        _add(
                            out,
                            g,
                            (name[victim.net], name[aggressor.net]),
                            victim,
                            aggressor,
                            (iv, ig),
                            routes,
                            heights,
                        )
    for c in out.values():
        rise = limits_of[c.group].rise_time
        assert rise is not None
        c.settle(rise.value)
    return sorted(out.values(), key=lambda c: (-c.estimate_pct, c.victim, c.aggressor)), delays.sources()


class _Routes:
    """Signal times along the tracks per net, built when a pair of the net is first seen."""

    def __init__(self, board: Board, delays: SolvedDelays, chains: dict[str, tuple[str, ...]]) -> None:
        self._board, self.delays, self._chains = board, delays, chains
        self._items = net_items(board)
        self._nets: dict[str, dict[int, tuple[tuple[float, float], ...]]] = {}

    def _at(self, net: str | None, index: int, seg: Segment, x: float, y: float) -> list[float] | None:
        """Time from each pad to the point of the track nearest to (x, y)."""
        assert net is not None
        if net not in self._nets:
            chain = self._chains.get(net, (net,))
            self._nets |= dict.fromkeys(chain, signal_times(self._board, chain, self.delays, self._items))
        times = self._nets[net].get(index)
        if times is None:
            return None
        dx, dy = seg.end.x - seg.start.x, seg.end.y - seg.start.y
        t = ((x - seg.start.x) * dx + (y - seg.start.y) * dy) / (dx * dx + dy * dy)
        return [t0 + (t1 - t0) * min(1.0, max(0.0, t)) for t0, t1 in times]

    def arrival(
        self, victim: Segment, aggressor: Segment, index: tuple[int, int], start: float, length: float
    ) -> Arrival | None:
        """When the noise of an overlap arrives, for its two ends; see Piece."""
        run = math.dist((victim.start.x, victim.start.y), (victim.end.x, victim.end.y))
        ux, uy = (victim.end.x - victim.start.x) / run, (victim.end.y - victim.start.y) / run
        at: list[tuple[list[float], list[float]]] = []
        for s in (start, start + length):
            x, y = victim.start.x + ux * s, victim.start.y + uy * s
            tv = self._at(victim.net, index[0], victim, x, y)
            ta = self._at(aggressor.net, index[1], aggressor, x, y)
            if tv is None or ta is None:
                return None
            at.append((tv, ta))
        (v0, a0), (v1, a1) = at

        def seen(driver: int, end: int) -> tuple[float, float] | None:
            if (v1[end] - v0[end]) * (a1[driver] - a0[driver]) < 0:
                return None  # the noise runs against the aggressor, here away from this pad
            lo, hi = sorted(((v0[end] + a0[driver]) / 2, (v1[end] + a1[driver]) / 2))
            return lo, hi

        return tuple(tuple(seen(d, e) for e in range(len(v0))) for d in range(len(a0)))


def _add(
    out: dict[tuple[str, str], Coupling],
    g: Group,
    names: tuple[str, str],
    victim: Segment,
    aggressor: Segment,
    index: tuple[int, int],
    routes: _Routes,
    heights: dict[str, float | None],
) -> None:
    delays = routes.delays
    over = parallel_overlap(victim, aggressor)
    h = heights.get(victim.layer)
    if over is None or not h:
        return
    length, dist, (mx, my) = over
    dz = 0.0 if victim.layer == aggressor.layer else (delays.via_length(victim.layer, aggressor.layer) or 0.0)
    d = math.hypot(dist, dz)
    if d > D_OVER_H_MAX * h:
        return
    assert g.rise_time is not None
    c = out.setdefault(names, Coupling(*names, g.name))
    c.length += length
    per_mm = delays.line_ps_per_mm(victim.layer, victim.width)
    if per_mm:
        c.lsat = min(c.lsat, g.rise_time.value / per_mm / 2)
    start = math.dist((victim.start.x, victim.start.y), (mx, my)) - length / 2
    placed = routes.arrival(victim, aggressor, index, start, length)
    c.pieces.append(
        Piece(
            length=length,
            d=d,
            h=h,
            at=(mx, my, victim.layer),
            width=victim.width,
            dz=dz,
            agg_layer=aggressor.layer,
            offset=dist,
            outer=delays.is_outer(victim.layer),
            track=index[0],
            start=start,
            lsat=g.rise_time.value / per_mm / 2 if per_mm else 1e-9,
            arrival=placed if per_mm else None,
        )
    )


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
                    f"coupled {c.length:.2f} mm in all, "
                    f"strongest stretch of one Lsat counted, Lsat {c.lsat:.2f} mm at {g.rise_time.given}); "
                    "not a simulation"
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
                    f"({listing}); each aggressor with its own strongest stretch (D-085); not a simulation"
                ),
            )
        )
    top = f"; worst {pairs[0].victim} <- {pairs[0].aggressor} {pairs[0].estimate_pct:.1f} %" if pairs else ""
    source = f"; {speeds}" if speeds else ""
    return CheckResult(findings, note=f"crosstalk screen: {len(pairs)} victim/aggressor pairs{top}{source}")
