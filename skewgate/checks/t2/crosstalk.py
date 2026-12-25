# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Check t2.crosstalk: coupled noise, bounded by a closed form and solved where the bound is over the limit.

A victim whose summed bound (below) is within the limit passes without a solve. The others are solved: the same
sum along the route with the Kb of each cross-section from the 2D solve (sim/noise.py, D-161), and a finding
gives the solved value (D-185). A piece without solver input keeps its bound. A finding names how much farther
away its strongest aggressor would have to run (D-200). Groups with a rise time and no
`max_crosstalk` are not judged: the note lists the victims with the largest solved noise (D-197).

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
one are summed, chosen by their solved values where the victim is solved; one finding per victim,
`victim <- a (+ b + c)`. Each part is the aggressor's own largest window: aggressors need not switch at
the same time, so noise from different places of the route can meet at the victim's end.
Sources: H. Johnson, M. Graham, "High-Speed Digital Design", Prentice Hall, 1993, ch. 5
(1/(1+(D/H)^2)); E. Bogatin, "Signal and Power Integrity - Simplified", 2nd ed., 2009,
ch. 10 (Kb, near-end saturation length).
"""

from __future__ import annotations

import fnmatch
import math
from collections import defaultdict
from dataclasses import dataclass, field, replace

from skewgate.board.graph import net_items
from skewgate.board.length import signal_times
from skewgate.board.model import Board, Segment
from skewgate.checks.registry import CheckResult, SkipCheck, check
from skewgate.checks.t1.spacing import parallel_overlap
from skewgate.constraints.model import Constraints
from skewgate.constraints.pairs import complement
from skewgate.constraints.schema import Group, SolderMask
from skewgate.report import methods
from skewgate.report.margins import up_to
from skewgate.report.model import Change, Finding, Severity
from skewgate.sim.coupled import NEXT_SOURCE, CoupledLine
from skewgate.sim.noise import (
    Arrival,
    CrosstalkPart,
    Piece,
    SolvedPart,
    add_up,
    in_range,
    piece_bound,
    piece_line,
    solve_part,
)
from skewgate.sim.outer_speed import SolvedDelays

D_OVER_H_MAX = 10.0  # beyond this the estimate is under 1 %
CELL_MM = 2.0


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
        return in_range(self.d_min, self.h, self.width, self.dz)

    @property
    def estimate_pct(self) -> float:
        if self.noise is not None:
            return 100.0 * self.noise
        k = min(1.0, self.length / self.lsat) if self.lsat > 0 else 1.0
        return 100.0 * k * piece_bound(self.d_min, self.h, self.width, self.dz, self.outer)

    def settle(self, rise_ps: float) -> None:
        """Add up the pieces: `noise` and the geometry of the strongest piece that decides it."""
        bounds = [p.bound for p in self.pieces]
        self.rise_ps = rise_ps
        self.noise, deciding = add_up(self.pieces, bounds, rise_ps)
        top = max((self.pieces[i] for i in deciding), key=lambda p: (p.bound, -p.d, p.length))
        self.d_min, self.h, self.at, self.width = top.d, top.h, top.at, top.width
        self.dz, self.agg_layer, self.offset, self.outer = top.dz, top.agg_layer, top.offset, top.outer
        self.strongest = top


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
        raise SkipCheck("no group has rise_time (needs a cited edge rate, docs/constraints.md)")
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
    pairs = {(name[a], name[b]) for a in name for b in (complement(a, name),) if b in name}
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
DISTANCE_STEP_MM = 0.01  # step of the distance a finding names
LISTED = 5  # victims the note names in groups with a rise time and no limit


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


class PartLines:
    """Solver input of a coupling: the cross-section of each piece, each made once per board."""

    def __init__(self, board: Board, mask: SolderMask | None = None) -> None:
        self._board = board
        self._delays = SolvedDelays(board, mask)  # the constraints' mask before the stackup's (D-154)
        self._known: dict[tuple[str, str, float, float], CoupledLine | None] = {}

    def line(self, p: Piece) -> CoupledLine | None:
        key = (p.at[2], p.agg_layer, p.width, p.offset)
        if key not in self._known:
            self._known[key] = piece_line(self._board, self._delays, p)
        return self._known[key]

    def part(self, c: Coupling) -> CrosstalkPart:
        return CrosstalkPart(c.aggressor, c.rise_ps, tuple(c.pieces), tuple(self.line(p) for p in c.pieces))


def solved_sum(pairs: list[Coupling], lines: PartLines) -> list[tuple[Coupling, SolvedPart]]:
    """The aggressors of one victim that are summed (D-085: two on the same layer, one on an adjacent layer),
    largest first, chosen by their solved noise. `pairs` come largest bound first, so the search ends at the
    first bound that is not above the values already held (D-185)."""
    out: list[tuple[Coupling, SolvedPart]] = []
    for keep, side in ((SUM_SAME_LAYER, False), (SUM_BROADSIDE, True)):
        held: list[tuple[Coupling, SolvedPart]] = []
        for c in pairs:
            if (c.dz > 0) != side:
                continue
            if len(held) == keep and c.estimate_pct / 100 <= held[-1][1].noise:
                break
            held.append((c, solve_part(lines.part(c))))
            held = sorted(held, key=lambda x: (-x[1].noise, x[0].aggressor))[:keep]
        out += held
    return sorted(out, key=lambda x: (-x[1].noise, x[0].aggressor))


def _subject(victim: str, parts: list[tuple[Coupling, SolvedPart]]) -> str:
    return f"{victim} <- " + " + ".join(c.aggressor for c, _ in parts)


def _largest(
    victims: dict[str, list[Coupling]], lines: PartLines
) -> list[tuple[float, str, list[tuple[Coupling, SolvedPart]]]]:
    """The LISTED victims with the largest solved noise (percent, victim, aggressors), for groups without a limit
    (D-197). Taken in the order of their bounds, so the search ends where no bound is above the values held."""
    screened = sum_parts([c for couplings in victims.values() for c in couplings])
    bounds = {v: sum(c.estimate_pct for c in ps) for v, ps in screened.items()}
    held: list[tuple[float, str, list[tuple[Coupling, SolvedPart]]]] = []
    for victim in sorted(bounds, key=lambda v: (-bounds[v], v)):
        if len(held) == LISTED and bounds[victim] <= held[-1][0]:
            break
        parts = solved_sum(victims[victim], lines)
        held.append((100 * sum(r.noise for _, r in parts), victim, parts))
        held = sorted(held, key=lambda x: (-round(x[0], 2), x[1]))[:LISTED]
    return held


def _moved(c: Coupling, away: float) -> Coupling:
    """The coupling with every piece `away` mm farther from the victim, sideways; lengths and times as drawn."""
    pieces = [replace(p, offset=p.offset + away, d=math.hypot(p.offset + away, p.dz)) for p in c.pieces]
    out = Coupling(c.victim, c.aggressor, c.group, c.length, lsat=c.lsat, pieces=pieces)
    out.settle(c.rise_ps)
    return out


def distance_for(
    pairs: list[Coupling], parts: list[tuple[Coupling, SolvedPart]], limit_pct: float, lines: PartLines
) -> tuple[list[str], float] | None:
    """(aggressors, mm farther away) at which the solved noise is within the limit (D-200): the strongest aggressor
    alone, else all that are summed; None when neither is enough within D_OVER_H_MAX heights. Each trial solves the
    moved pieces again and lets the next neighbour take the place of one that moved out of the sum."""
    names = [c.aggressor for c, _ in parts]
    far = math.ceil(D_OVER_H_MAX * max(p.h for c, _ in parts for p in c.pieces) / DISTANCE_STEP_MM)

    def within(moved: list[str], steps: int) -> bool:
        away = steps * DISTANCE_STEP_MM
        trial = [_moved(c, away) if c.aggressor in moved else c for c in pairs]
        trial.sort(key=lambda c: (-c.estimate_pct, c.aggressor))
        return 100 * sum(r.noise for _, r in solved_sum(trial, lines)) <= limit_pct + 1e-9

    for moved in (names[:1], names) if len(names) > 1 else (names,):
        if not within(moved, far):
            continue
        low, high = 0, far  # over the limit, within it
        while high - low > 1:
            middle = (low + high) // 2
            low, high = (low, middle) if within(moved, middle) else (middle, high)
        return moved, high * DISTANCE_STEP_MM
    return None


def _advice(found: tuple[list[str], float] | None) -> str:
    if found is None:
        return "no distance to these aggressors alone brings it within the limit"
    names, away = found
    each = " each" if len(names) > 1 else ""
    return f"within the limit with {' and '.join(names)}{each} {away:.2f} mm farther away, same coupled length"


def _describe(name: str, r: SolvedPart) -> str:
    if not r.solved:
        return f"{name} {100 * r.noise:.2f} % (bound, no cross-section solved)"
    rest = f", {100 * r.bound_share:.0f} % of it from bounds" if r.bound_share >= 0.005 else ""
    return f"{name} {100 * r.noise:.2f} % ({r.solved} cross-sections, largest Kb {r.kb:.4f}{rest})"


@check("t2.crosstalk", 2)
def crosstalk(board: Board, constraints: Constraints) -> CheckResult:
    pairs, speeds = _screen(board, constraints)
    limits = {g.name: g for g in constraints.spec.groups}
    findings: list[Finding] = []
    by_victim: dict[str, list[Coupling]] = defaultdict(list)
    for c in pairs:
        by_victim[c.victim].append(c)
    lines = PartLines(board, constraints.spec.solder_mask)
    worst: tuple[float, str] | None = None
    solved = 0
    sums: dict[str, list[tuple[float, str]]] = {}  # per group; the screen's upper bound where it is enough
    for victim, screened in sum_parts(pairs).items():
        g = limits[screened[0].group]
        assert g.rise_time is not None
        if g.max_crosstalk is None:
            continue  # listed by _largest
        bound = sum(c.estimate_pct for c in screened)
        if bound <= g.max_crosstalk.value + 1e-9:
            sums.setdefault(g.name, []).append((bound, victim))
            continue  # the screen is an upper bound: nothing to solve
        solved += 1
        parts = solved_sum(by_victim[victim], lines)
        total = 100 * sum(r.noise for _, r in parts)
        subject = _subject(victim, parts)
        sums.setdefault(g.name, []).append((total, victim))
        if worst is None or (-round(total, 2), subject) < (-round(worst[0], 2), worst[1]):  # the findings' order
            worst = (total, subject)
        if total <= g.max_crosstalk.value + 1e-9:
            continue
        c0 = parts[0][0]
        away = distance_for(by_victim[victim], parts, g.max_crosstalk.value, lines)
        findings.append(
            Finding(
                rule_id="t2.crosstalk",
                group=g.name,
                change=Change(action="move away", mm=round(away[1], 2)) if away else None,
                method=methods.SOLVER_2D_COUPLED if any(r.solved for _, r in parts) else methods.CROSSTALK_SCREEN,
                tier=2,
                severity=Severity.WARNING,
                subject=subject,
                x=round(c0.at[0], 3),
                y=round(c0.at[1], 3),
                layer=c0.at[2],
                measured=round(total, 2),
                limit=g.max_crosstalk.value,
                unit="pct",
                source=f"{g.max_crosstalk.source}; estimate: {NEXT_SOURCE}",
                message=(
                    f"group {g.name}: coupled noise {total:.1f} % of the aggressor swing, 2D cross-section solves "
                    f"added up along the route (D-161), rise time {g.rise_time.given}: "
                    + ", ".join(_describe(c.aggressor, r) for c, r in parts)
                    + f"; closest at D {c0.d_min:.3f} mm, H {c0.h:.3f} mm; "
                    f"{_advice(away)}; "
                    f"upper bound of the screen {bound:.1f} %; no reflections, not sign-off"
                ),
            )
        )
    findings.sort(key=lambda f: (-(f.measured or 0.0), f.subject))
    note = f"crosstalk: {len(by_victim)} victims, {len(pairs)} pairs; {solved} over the limit in the screen and solved"
    if worst is not None:
        note += f", {len(findings)} over it solved; worst {worst[1]} {worst[0]:.1f} %"
    elif pairs:
        note += f"; worst bound {pairs[0].victim} <- {pairs[0].aggressor} {pairs[0].estimate_pct:.1f} %"
    unlimited = {v: ps for v, ps in by_victim.items() if limits[ps[0].group].max_crosstalk is None}
    if unlimited:
        rows: list[str] = []
        for pct, victim, parts in _largest(unlimited, lines):
            x, y, layer = parts[0][0].at
            rows.append(f"{_subject(victim, parts)} {pct:.1f} % at {x:.1f}/{y:.1f} {layer}")
        note += f"; {len(unlimited)} victims without max_crosstalk, not judged; largest solved noise: {', '.join(rows)}"
    margins = tuple(
        up_to("t2.crosstalk", name, rows, limit.value, "%")
        for name, rows in sorted(sums.items())
        if (limit := limits[name].max_crosstalk) is not None
    )
    return CheckResult(findings, note=note + (f"; {speeds}" if speeds else ""), margins=margins)
