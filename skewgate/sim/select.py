# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Pick the few board sections worth a field solve, from closed-form screens.

Candidates, each with a score (higher = more worth solving):
- impedance: outer-layer segments of delay-group nets whose closed-form Z0
  deviates from the impedance target (score = relative deviation);
- diff_impedance: the longest side-by-side run per differential pair, layer, width and target,
  scored by a coarse (3-cell, extrapolated) 2D solve of Zdiff = 2 Zodd against the differential target;
- crosstalk: victim/aggressor pairs of the t2 screen (score = estimate %/100);
- via_stub: stubs over the group limit (score = stub / limit - 1).
Order is deterministic: score descending, then kind, net, location.
"""

from __future__ import annotations

import fnmatch
import math
from dataclasses import dataclass, replace

from skewgate.board.delay import StackupDelays
from skewgate.board.graph import net_items
from skewgate.board.model import Board
from skewgate.checks.registry import SkipCheck
from skewgate.checks.t1.spacing import parallel_overlap
from skewgate.checks.t2.crosstalk import Coupling, Piece, crosstalk_pairs, sum_parts
from skewgate.checks.t2.via_stub import via_stubs
from skewgate.constraints.model import Constraints
from skewgate.constraints.pairs import complement
from skewgate.constraints.schema import ImpedanceTarget
from skewgate.sim.coupled import CoupledLine, SolveError, single_line, solve_extrapolated
from skewgate.sim.microstrip import OuterSection, line_z0, outer_section
from skewgate.sim.openems import Microstrip, microstrip_from_board

SECTION_MAX_MM = 20.0  # sections are cut to this length around the finding


@dataclass(frozen=True)
class CrosstalkPart:
    """One aggressor of a crosstalk section: its parallel pieces and the cross-section of each
    (None: no solver input, the piece keeps its tier-2 bound)."""

    aggressor: str
    rise_ps: float
    pieces: tuple[Piece, ...]
    lines: tuple[CoupledLine | None, ...]


@dataclass(frozen=True)
class Section:
    kind: str  # impedance | diff_impedance | crosstalk | via_stub
    net: str
    score: float
    x: float
    y: float
    layer: str
    detail: str
    microstrip: Microstrip | None = None  # outer-layer impedance: the line for openEMS
    outer: OuterSection | None = None  # outer-layer impedance: cross-section for the own solve (D-184)
    target: ImpedanceTarget | None = None
    coupled: CoupledLine | None = None  # crosstalk and diff_impedance sections with stackup data
    group: str = ""  # crosstalk: the victim's group
    stub: float = 0.0  # via_stub: longest stub, mm
    eps_r: float = 0.0  # via_stub: dielectric the stub passes (0: unknown)
    parts: tuple[CrosstalkPart, ...] = ()  # crosstalk: the section's aggressor, then the others summed (D-085)


def _group_nets(board: Board, constraints: Constraints) -> list[str]:
    names = sorted(n.name for n in board.nets)
    pats = [p for g in constraints.spec.groups for p in g.nets]
    return [n for n in names if any(fnmatch.fnmatchcase(n, p) for p in pats)]


def target_for(
    constraints: Constraints, layer: str, net: str = "", near: float = math.inf, differential: bool = False
) -> ImpedanceTarget | None:
    """Most specific single-ended (or differential) target for a trace on `layer` of `net` whose
    middle lies `near` mm from the closest endpoint pad; file order breaks ties (phase-9/02)."""
    best: ImpedanceTarget | None = None
    for t in constraints.spec.impedance:
        if t.differential != differential or not any(fnmatch.fnmatchcase(layer, p) for p in t.layers):
            continue
        if t.nets and not any(fnmatch.fnmatchcase(net, p) for p in t.nets):
            continue
        if t.breakout is not None and near > t.breakout.value:
            continue
        if best is None or t.specificity > best.specificity:
            best = t
    return best


def _endpoint_pads(board: Board, constraints: Constraints) -> list[tuple[float, float, float]]:
    """(x, y, half the pad's larger side) of every pad of an `endpoints` device."""
    refs = {r for ends in constraints.spec.endpoints.values() for r in ends}
    return [
        (p.position.x, p.position.y, max(p.size) / 2)
        for p in board.pads
        if any(fnmatch.fnmatchcase(p.refdes, r) for r in refs)
    ]


def _nearest(pads: list[tuple[float, float, float]], x: float, y: float) -> float:
    """Distance to the nearest pad edge, taking each pad as a circle over its larger side
    (rotation-free and on the near side: a trace in the pin field counts as breakout)."""
    return min((max(0.0, math.hypot(x - px, y - py) - r) for px, py, r in pads), default=math.inf)


def impedance_candidates(board: Board, constraints: Constraints) -> list[Section]:
    nets = set(_group_nets(board, constraints))
    pads = _endpoint_pads(board, constraints) if any(t.breakout for t in constraints.spec.impedance) else []
    best: dict[tuple[str, str, float, str], tuple[float, int]] = {}
    chosen: dict[tuple[str, str, float, str], ImpedanceTarget | None] = {}
    for i, s in enumerate(board.segments):
        if s.net in nets:
            ln = math.hypot(s.end.x - s.start.x, s.end.y - s.start.y)
            near = _nearest(pads, (s.start.x + s.end.x) / 2, (s.start.y + s.end.y) / 2)
            target = target_for(constraints, s.layer, s.net, near)
            key = (s.net, s.layer, round(s.width, 4), target.name if target else "")
            chosen[key] = target
            if key not in best or ln > best[key][0]:
                best[key] = (ln, i)
    out: list[Section] = []
    delays = StackupDelays(board)
    outer_z0: dict[OuterSection, float] = {}
    z0: dict[CoupledLine, float] = {}  # traces share a few cross-sections: solve each once
    for key, (ln, i) in sorted(best.items()):
        net, layer, width, _ = key
        target = chosen[key]
        if target is None or ln <= 0:
            continue
        s = board.segments[i]
        mx, my = (s.start.x + s.end.x) / 2, (s.start.y + s.end.y) / 2
        ms = microstrip_from_board(board, layer, width, min(ln, SECTION_MAX_MM))
        if ms is not None and (got := outer_section(delays, layer, width)) is not None:
            outer = got[0] if got[0].copper else replace(got[0], copper=ms.copper)
            if outer not in outer_z0:
                outer_z0[outer] = line_z0(outer, level=0)  # ranking only
            dev = abs(outer_z0[outer] - target.target.value) / target.target.value
            detail = "with solder mask" if outer.mask else "without solder mask (no thickness or eps_r in the stackup)"
            out.append(Section("impedance", net, dev, mx, my, layer, detail, ms, outer, target))
            continue
        cl = _stripline(board, delays, layer, width)  # inner layer: own 2D solve (phase-14/01)
        if cl is None:
            continue
        if cl not in z0:
            try:
                z0[cl] = solve_extrapolated(cl, cells=3).z0  # ranking only
            except SolveError:
                continue
        dev = abs(z0[cl] - target.target.value) / target.target.value
        detail = f"coarse stripline Z0 {z0[cl]:.1f} ohm vs target {target.target.given} (w {width:g} mm)"
        out.append(Section("impedance", net, dev, mx, my, layer, detail, target=target, coupled=cl))
    return out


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
        return CoupledLine(c.width, _gap(c.offset, c.width, broadside=True), below[0], er, copper, top=top, sep=sep[0])
    return cross_section(board, delays, layer, c.width, _gap(c.d, c.width))


def _stripline(board: Board, delays: StackupDelays, layer: str, width: float) -> CoupledLine | None:
    """Single trace on an inner layer between its two dielectrics; None on an outer layer or
    without dielectric data."""
    below, above = delays.dielectric_sides(layer)
    if not (below and above) or width <= 0:
        return None
    cu = {la.name: la.thickness for la in (board.stackup.layers if board.stackup else ())}
    er = (below[0] * below[1] + above[0] * above[1]) / (below[0] + above[0])
    return single_line(width, below[0], er, cu.get(layer) or 0.035, above[0])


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


def _pair_nets(board: Board, constraints: Constraints) -> list[tuple[str, str]]:
    """(P, N) net names of the routed pairs in groups with `pairs: true`."""
    names = {n.name for n in board.nets}
    pats = [p for g in constraints.spec.groups if g.pairs for p in g.nets]
    members = {n for n in names if any(fnmatch.fnmatchcase(n, p) for p in pats)}
    return [(n, c) for n in sorted(members) if (c := complement(n)) is not None and c in members]


PAIR_GAP_MAX_H = 4.0  # side-by-side runs farther apart than 4 dielectric heights are not treated as a pair
PAIR_RUN_MIN_MM = 1.0  # shorter side-by-side runs (about 6 ps) are splits around vias and pads, not routing


def differential_candidates(board: Board, constraints: Constraints) -> list[Section]:
    if not any(t.differential for t in constraints.spec.impedance):
        return []
    pairs = _pair_nets(board, constraints)
    if not pairs:
        return []
    pads = _endpoint_pads(board, constraints) if any(t.breakout for t in constraints.spec.impedance) else []
    by_net: dict[tuple[str, str], list[int]] = {}
    for i, s in enumerate(board.segments):
        if s.net:
            by_net.setdefault((s.net, s.layer), []).append(i)
    delays = StackupDelays(board)
    # per (pair, layer, width, target, gap): total side-by-side length and the longest piece
    runs: dict[tuple[str, str, float, str, float], tuple[float, float, float, float, ImpedanceTarget]] = {}
    probe = {la: cross_section(board, delays, la, 1.0, 1.0) for la in board.copper_layers}
    for p, n in pairs:
        for layer in board.copper_layers:
            cl0 = probe[layer]
            if cl0 is None:
                continue
            for i in by_net.get((p, layer), []):
                a = board.segments[i]
                for j in by_net.get((n, layer), []):
                    b = board.segments[j]
                    if abs(a.width - b.width) > 1e-6:
                        continue
                    ov = parallel_overlap(a, b)
                    if ov is None:
                        continue
                    length, dist, (mx, my) = ov
                    gap = dist - a.width
                    if gap <= 0 or gap > PAIR_GAP_MAX_H * cl0.height:
                        continue
                    near = _nearest(pads, mx, my)
                    target = target_for(constraints, layer, p, near, differential=True)
                    if target is None:
                        continue
                    key = (p, layer, round(a.width, 4), target.name, round(gap, 2))
                    total, piece, x, y, _ = runs.get(key, (0.0, 0.0, mx, my, target))
                    if length > piece:
                        piece, x, y = length, mx, my
                    runs[key] = (total + length, piece, x, y, target)
    # the dominant gap per pair, layer, width and target: a short split around a via or pad does
    # not stand for the pair's routing
    best: dict[tuple[str, str, float, str], tuple[float, float, float, float, ImpedanceTarget]] = {}
    for (p, layer, width, name, gap), (total, _, x, y, target) in sorted(runs.items()):
        if total < PAIR_RUN_MIN_MM:
            continue
        key = (p, layer, width, name)
        if key not in best or total > best[key][0]:
            best[key] = (total, gap, x, y, target)
    out: list[Section] = []
    zdiff: dict[CoupledLine, float] = {}  # pairs share a few cross-sections: solve each once
    for (p, layer, width, _), (total, gap, mx, my, target) in sorted(best.items()):
        cl = cross_section(board, delays, layer, width, gap)
        if cl is None:
            continue
        if cl not in zdiff:
            try:
                zdiff[cl] = 2 * solve_extrapolated(cl, cells=3).z_odd  # ranking only, within ~7 %
            except SolveError:
                continue
        zd = zdiff[cl]
        dev = abs(zd - target.target.value) / target.target.value
        detail = (
            f"coarse Zdiff {zd:.1f} ohm vs target {target.target.given} "
            f"(w {width:g} gap {gap:.2f} mm, {total:.1f} mm side by side)"
        )
        out.append(Section("diff_impedance", p, dev, mx, my, layer, detail, target=target, coupled=cl))
    return out


def crosstalk_candidates(board: Board, constraints: Constraints) -> list[Section]:
    try:
        pairs = crosstalk_pairs(board, constraints)
    except SkipCheck:
        return []
    delays = StackupDelays(board)
    parts = sum_parts(pairs)

    known: dict[tuple[str, str, float, float], CoupledLine | None] = {}

    def line(p: Piece) -> CoupledLine | None:
        key = (p.at[2], p.agg_layer, p.width, p.offset)
        if key not in known:
            known[key] = piece_line(board, delays, p)
        return known[key]

    def part(c: Coupling) -> CrosstalkPart:
        return CrosstalkPart(c.aggressor, c.rise_ps, tuple(c.pieces), tuple(line(p) for p in c.pieces))

    out: list[Section] = []
    for c in pairs:
        assert c.strongest is not None
        others = [part(o) for o in parts.get(c.victim, []) if o is not c]
        out.append(
            Section(
                "crosstalk",
                c.victim,
                c.estimate_pct / 100,
                c.at[0],
                c.at[1],
                c.at[2],
                f"aggressor {c.aggressor}, screen {c.estimate_pct:.1f} %",
                coupled=line(c.strongest),
                group=c.group,
                parts=(part(c), *others),
            )
        )
    return out


def via_stub_candidates(board: Board, constraints: Constraints) -> list[Section]:
    delays = StackupDelays(board)
    by_net = net_items(board)  # once per board, not per net (phase-18/01)
    out: list[Section] = []
    for g in constraints.spec.groups:
        if g.max_stub is None:
            continue
        for net in sorted(n.name for n in board.nets if any(fnmatch.fnmatchcase(n.name, p) for p in g.nets)):
            for vi, (top, bottom), used, stub in via_stubs(board, net, by_net, delays):
                if stub > g.max_stub.value:
                    v = board.vias[vi]
                    hi, lo = used[0], used[-1]
                    up, down = delays.via_length(top, hi) or 0.0, delays.via_length(lo, bottom) or 0.0
                    span = (top, hi) if up >= down else (lo, bottom)
                    diel = delays.dielectric_between(*span)
                    out.append(
                        Section(
                            "via_stub",
                            net,
                            stub / g.max_stub.value - 1,
                            v.position.x,
                            v.position.y,
                            v.layers[0],
                            f"stub {stub:.2f} mm ({span[0]}-{span[1]})",
                            stub=stub,
                            eps_r=diel[1] if diel else 0.0,
                        )
                    )
    return out


def select_sections(board: Board, constraints: Constraints) -> list[Section]:
    """All candidates in solve order; the caller applies the budget."""
    found = (
        impedance_candidates(board, constraints)
        + differential_candidates(board, constraints)
        + crosstalk_candidates(board, constraints)
        + via_stub_candidates(board, constraints)
    )
    unique: dict[tuple[str, str], Section] = {}  # one section per kind and net: the worst
    for s in found:
        key = (s.kind, s.net)
        if key not in unique or s.score > unique[key].score:
            unique[key] = s
    return sorted(unique.values(), key=lambda s: (-s.score, s.kind, s.net, s.x, s.y))
