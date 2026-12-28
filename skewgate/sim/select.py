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
import re
from collections import defaultdict
from dataclasses import dataclass, replace

from skewgate.board.delay import StackupDelays
from skewgate.board.graph import net_items
from skewgate.board.model import Board
from skewgate.checks.registry import SkipCheck
from skewgate.checks.t1.spacing import parallel_overlap
from skewgate.checks.t2.crosstalk import PartLines, crosstalk_pairs, sum_parts
from skewgate.checks.t2.via_stub import stub_span, via_stubs
from skewgate.constraints.model import Constraints
from skewgate.constraints.pairs import complement
from skewgate.constraints.schema import ImpedanceTarget
from skewgate.sim.coupled import CoupledLine, SolveError, single_line, solve_extrapolated
from skewgate.sim.microstrip import OuterSection, line_z0, outer_section, pair_zdiff
from skewgate.sim.noise import CrosstalkPart, cross_section
from skewgate.sim.openems import Microstrip, microstrip_from_board
from skewgate.sim.outer_speed import SolvedDelays

SECTION_MAX_MM = 20.0  # sections are cut to this length around the finding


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
    outer: OuterSection | None = None  # outer-layer trace or pair: cross-section for the own solve (D-184)
    target: ImpedanceTarget | None = None
    coupled: CoupledLine | None = None  # crosstalk and diff_impedance sections with stackup data
    group: str = ""  # crosstalk: the victim's group
    width: float = 0.0  # impedance kinds: trace width, mm
    length: float = 0.0  # impedance kinds: longest straight piece of `nets` (pair: length side by side), mm
    total: float = math.inf  # impedance kinds: all pieces of the net with most of them, mm
    nets: tuple[str, ...] = ()  # impedance kinds: every net with this cross-section, layer and target (D-188)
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
    return [(*p.middle, max(p.size) / 2) for p in board.pads if any(fnmatch.fnmatchcase(p.refdes, r) for r in refs)]


def _nearest(pads: list[tuple[float, float, float]], x: float, y: float) -> float:
    """Distance to the nearest pad edge, taking each pad as a circle over its larger side
    (rotation-free and on the near side: a trace in the pin field counts as breakout)."""
    return min((max(0.0, math.hypot(x - px, y - py) - r) for px, py, r in pads), default=math.inf)


def mask_note(s: OuterSection) -> str:
    return "with solder mask" if s.mask else "without solder mask (no thickness or eps_r known)"


def impedance_candidates(board: Board, constraints: Constraints) -> list[Section]:
    nets = set(_group_nets(board, constraints))
    pads = _endpoint_pads(board, constraints) if any(t.breakout for t in constraints.spec.impedance) else []
    best: dict[tuple[str, str, float, str], tuple[float, int]] = {}
    chosen: dict[tuple[str, str, float, str], ImpedanceTarget | None] = {}
    total: dict[tuple[str, str, float, str], float] = defaultdict(float)
    for i, s in enumerate(board.segments):
        if s.net in nets:
            ln = math.hypot(s.end.x - s.start.x, s.end.y - s.start.y)
            near = _nearest(pads, (s.start.x + s.end.x) / 2, (s.start.y + s.end.y) / 2)
            target = target_for(constraints, s.layer, s.net, near)
            key = (s.net, s.layer, round(s.width, 4), target.name if target else "")
            chosen[key] = target
            total[key] += ln
            if key not in best or ln > best[key][0]:
                best[key] = (ln, i)
    out: list[Section] = []
    delays = SolvedDelays(board, constraints.spec.solder_mask)  # mask data as in t1.skew (D-154)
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
            detail = mask_note(outer)
            out.append(
                Section(
                    "impedance",
                    net,
                    dev,
                    mx,
                    my,
                    layer,
                    detail,
                    ms,
                    outer,
                    target,
                    width=width,
                    length=ln,
                    total=total[key],
                )
            )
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
        out.append(
            Section(
                "impedance",
                net,
                dev,
                mx,
                my,
                layer,
                detail,
                target=target,
                coupled=cl,
                width=width,
                length=ln,
                total=total[key],
            )
        )
    return out


def _stripline(board: Board, delays: StackupDelays, layer: str, width: float) -> CoupledLine | None:
    """Single trace on an inner layer between its two dielectrics; None on an outer layer or
    without dielectric data."""
    below, above = delays.dielectric_sides(layer)
    if not (below and above) or width <= 0:
        return None
    cu = {la.name: la.thickness for la in (board.stackup.layers if board.stackup else ())}
    er = (below[0] * below[1] + above[0] * above[1]) / (below[0] + above[0])
    return single_line(width, below[0], er, cu.get(layer) or 0.035, above[0])


def _pair_nets(board: Board, constraints: Constraints) -> list[tuple[str, str]]:
    """(P, N) net names of the routed pairs in groups with `pairs: true`."""
    names = {n.name for n in board.nets}
    pats = [p for g in constraints.spec.groups if g.pairs for p in g.nets]
    members = {n for n in names if any(fnmatch.fnmatchcase(n, p) for p in pats)}
    return [(n, c) for n in sorted(members) if (c := complement(n, members)) is not None and c in members]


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
    delays = SolvedDelays(board, constraints.spec.solder_mask)  # mask data as in t1.skew (D-154)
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
    zdiff: dict[CoupledLine | OuterSection, float] = {}  # pairs share a few cross-sections: solve each once
    for (p, layer, width, _), (total, gap, mx, my, target) in sorted(best.items()):
        cl = cross_section(board, delays, layer, width, gap)
        if cl is None:
            continue
        pair: OuterSection | None = None
        if (got := outer_section(delays, layer, width, gap)) is not None:  # with the solder mask (phase-39/02)
            pair = got[0] if got[0].copper else replace(got[0], copper=cl.copper)
        shape = pair or cl
        if shape not in zdiff:
            try:  # ranking only
                zdiff[shape] = pair_zdiff(pair, 0) if pair else 2 * solve_extrapolated(cl, cells=3).z_odd
            except SolveError:
                continue
        zd = zdiff[shape]
        dev = abs(zd - target.target.value) / target.target.value
        detail = f"coarse Zdiff {zd:.1f} ohm vs target {target.target.given} (w {width:g} gap {gap:.2f} mm)"
        out.append(
            Section(
                "diff_impedance",
                p,
                dev,
                mx,
                my,
                layer,
                detail,
                None,
                pair,
                target,
                cl,
                width=width,
                length=total,
                total=total,
            )
        )
    return out


def crosstalk_candidates(board: Board, constraints: Constraints) -> list[Section]:
    try:
        pairs = crosstalk_pairs(board, constraints)
    except SkipCheck:
        return []
    parts = sum_parts(pairs)
    lines = PartLines(board, constraints.spec.solder_mask)
    out: list[Section] = []
    for c in pairs:
        assert c.strongest is not None
        others = [lines.part(o) for o in parts.get(c.victim, []) if o is not c]
        out.append(
            Section(
                "crosstalk",
                c.victim,
                c.estimate_pct / 100,
                c.at[0],
                c.at[1],
                c.at[2],
                f"aggressor {c.aggressor}, screen {c.estimate_pct:.1f} %",
                coupled=lines.line(c.strongest),
                group=c.group,
                parts=(lines.part(c), *others),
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
                    span = stub_span(delays, (top, bottom), used)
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


def natural(name: str) -> tuple[tuple[int, int, str], ...]:
    """Sort key with numbers in their order: DQ2 before DQ10."""
    return tuple((0, int(x), "") if x.isdigit() else (1, 0, x) for x in re.split(r"(\d+)", name) if x)


def _merge(sections: list[Section]) -> list[Section]:
    """One section per layer, cross-section and target (D-188): the first net by name stands for all of them, at its
    own longest piece."""
    groups: dict[tuple[object, ...], list[Section]] = {}
    for s in sections:
        key = (s.kind, s.layer, s.width, s.outer, s.coupled, s.target.name if s.target else "")
        groups.setdefault(key, []).append(s)
    out: list[Section] = []
    for same in groups.values():
        same.sort(key=lambda s: (natural(s.net), -s.length))
        nets = tuple(dict.fromkeys(s.net for s in same))
        out.append(replace(same[0], nets=nets, length=max(s.length for s in same), total=max(s.total for s in same)))
    return out


def impedance_sections(board: Board, constraints: Constraints) -> list[Section]:
    """Traces and pairs with an impedance target, one section per layer, cross-section and target, worst first."""
    pairs = differential_candidates(board, constraints)
    # a trace solved with its partner is not judged again alone: Z0 of one trace leaves the partner out (D-188)
    names = {n.name for n in board.nets}
    as_pair = {(n, s.layer, s.width) for s in pairs for n in (s.net, complement(s.net, names))}
    alone = [s for s in impedance_candidates(board, constraints) if (s.net, s.layer, s.width) not in as_pair]
    return sorted(_merge(alone + pairs), key=_worst_first)


def via_stub_sections(board: Board, constraints: Constraints) -> list[Section]:
    """The longest via stub of every net that has one over its limit, worst first."""
    stubs: dict[str, Section] = {}
    for s in via_stub_candidates(board, constraints):
        if s.net not in stubs or s.score > stubs[s.net].score:
            stubs[s.net] = s
    return sorted(stubs.values(), key=_worst_first)


def _worst_first(s: Section) -> tuple[float, str, str, float, float]:
    return -s.score, s.kind, s.net, s.x, s.y


def select_sections(board: Board, constraints: Constraints) -> list[Section]:
    """Every section of t2.impedance and t3.field_solve; crosstalk takes its own way (D-185)."""
    return sorted(
        impedance_sections(board, constraints) + via_stub_sections(board, constraints),
        key=_worst_first,
    )
