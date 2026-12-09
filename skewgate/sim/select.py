# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Pick the few board sections worth a field solve, from closed-form screens.

Candidates, each with a score (higher = more worth solving):
- impedance: outer-layer segments of delay-group nets whose closed-form Z0
  deviates from the impedance target (score = relative deviation);
- crosstalk: victim/aggressor pairs of the t2 screen (score = estimate %/100);
- via_stub: stubs over the group limit (score = stub / limit - 1).
Order is deterministic: score descending, then kind, net, location.
"""

from __future__ import annotations

import fnmatch
import math
from dataclasses import dataclass

from skewgate.board.delay import StackupDelays
from skewgate.board.model import Board
from skewgate.checks.registry import SkipCheck
from skewgate.checks.t2.crosstalk import Coupling, crosstalk_pairs
from skewgate.checks.t2.via_stub import via_stubs
from skewgate.constraints.model import Constraints
from skewgate.constraints.schema import ImpedanceTarget
from skewgate.sim.coupled import CoupledLine
from skewgate.sim.openems import Microstrip, microstrip_from_board

SECTION_MAX_MM = 20.0  # sections are cut to this length around the finding


@dataclass(frozen=True)
class Section:
    kind: str  # impedance | crosstalk | via_stub
    net: str
    score: float
    x: float
    y: float
    layer: str
    detail: str
    microstrip: Microstrip | None = None  # set for impedance sections
    target: ImpedanceTarget | None = None
    coupled: CoupledLine | None = None  # set for same-layer crosstalk sections with stackup data
    group: str = ""  # crosstalk: the victim's group
    factor: float = 1.0  # crosstalk: min(1, coupled length / Lsat)


def _group_nets(board: Board, constraints: Constraints) -> list[str]:
    names = sorted(n.name for n in board.nets)
    pats = [p for g in constraints.spec.groups for p in g.nets]
    return [n for n in names if any(fnmatch.fnmatchcase(n, p) for p in pats)]


def target_for(constraints: Constraints, layer: str, net: str = "", near: float = math.inf) -> ImpedanceTarget | None:
    """Most specific single-ended target for a trace on `layer` of `net` whose middle lies `near`
    mm from the closest endpoint pad; file order breaks ties (phase-9/02)."""
    best: ImpedanceTarget | None = None
    for t in constraints.spec.impedance:
        if t.differential or not any(fnmatch.fnmatchcase(layer, p) for p in t.layers):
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
    for key, (ln, i) in sorted(best.items()):
        net, layer, width, _ = key
        target = chosen[key]
        ms = microstrip_from_board(board, layer, width, min(ln, SECTION_MAX_MM))
        if target is None or ms is None or ln <= 0:
            continue
        dev = abs(ms.z0 - target.target.value) / target.target.value
        s = board.segments[i]
        detail = f"closed-form Z0 {ms.z0:.1f} ohm vs target {target.target.given} (w {width:g} mm)"
        mx, my = (s.start.x + s.end.x) / 2, (s.start.y + s.end.y) / 2
        out.append(Section("impedance", net, dev, mx, my, layer, detail, ms, target))
    return out


def coupled_line_from_board(board: Board, delays: StackupDelays, c: Coupling) -> CoupledLine | None:
    """Cross-section of a pair at its closest point; None for touching edges, outer-layer
    broadside pairs or a stackup without dielectric data. An inner layer becomes a stripline with
    the thickness-weighted eps_r of the dielectrics involved; an adjacent-layer pair becomes a
    broadside stripline (strip 1 on the lower layer)."""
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
        if below is None or sep is None or above is None:
            return None
        parts = (below, sep, above)
        er = sum(h * e for h, e in parts) / sum(h for h, _ in parts)
        return CoupledLine(c.width, c.offset - c.width, below[0], er, copper, top=above[0], sep=sep[0])
    gap = c.d_min - c.width
    if gap <= 0:
        return None
    below, above = delays.dielectric_sides(layer)
    if below and above:
        er = (below[0] * below[1] + above[0] * above[1]) / (below[0] + above[0])
        return CoupledLine(c.width, gap, below[0], er, copper, top=above[0])
    side = below or above
    if side is None:
        return None
    return CoupledLine(c.width, gap, side[0], side[1], copper)


def crosstalk_candidates(board: Board, constraints: Constraints) -> list[Section]:
    try:
        pairs = crosstalk_pairs(board, constraints)
    except SkipCheck:
        return []
    delays = StackupDelays(board)
    out: list[Section] = []
    for c in pairs:
        factor = min(1.0, c.length / c.lsat) if c.lsat > 0 else 1.0
        out.append(
            Section(
                "crosstalk",
                c.victim,
                c.estimate_pct / 100,
                c.at[0],
                c.at[1],
                c.at[2],
                f"aggressor {c.aggressor}, screen {c.estimate_pct:.1f} %",
                coupled=coupled_line_from_board(board, delays, c),
                group=c.group,
                factor=factor,
            )
        )
    return out


def via_stub_candidates(board: Board, constraints: Constraints) -> list[Section]:
    out: list[Section] = []
    for g in constraints.spec.groups:
        if g.max_stub is None:
            continue
        for net in sorted(n.name for n in board.nets if any(fnmatch.fnmatchcase(n.name, p) for p in g.nets)):
            for vi, _, _, stub in via_stubs(board, net):
                if stub > g.max_stub.value:
                    v = board.vias[vi]
                    out.append(
                        Section(
                            "via_stub",
                            net,
                            stub / g.max_stub.value - 1,
                            v.position.x,
                            v.position.y,
                            v.layers[0],
                            f"stub {stub:.2f} mm",
                        )
                    )
    return out


def select_sections(board: Board, constraints: Constraints) -> list[Section]:
    """All candidates in solve order; the caller applies the budget."""
    found = (
        impedance_candidates(board, constraints)
        + crosstalk_candidates(board, constraints)
        + via_stub_candidates(board, constraints)
    )
    unique: dict[tuple[str, str], Section] = {}  # one section per kind and net: the worst
    for s in found:
        key = (s.kind, s.net)
        if key not in unique or s.score > unique[key].score:
            unique[key] = s
    return sorted(unique.values(), key=lambda s: (-s.score, s.kind, s.net, s.x, s.y))
