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

from skewgate.board.model import Board
from skewgate.checks.registry import SkipCheck
from skewgate.checks.t2.crosstalk import crosstalk_pairs
from skewgate.checks.t2.via_stub import via_stubs
from skewgate.constraints.model import Constraints
from skewgate.constraints.schema import ImpedanceTarget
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


def _group_nets(board: Board, constraints: Constraints) -> list[str]:
    names = sorted(n.name for n in board.nets)
    pats = [p for g in constraints.spec.groups for p in g.nets]
    return [n for n in names if any(fnmatch.fnmatchcase(n, p) for p in pats)]


def _target(constraints: Constraints, layer: str) -> ImpedanceTarget | None:
    for t in constraints.spec.impedance:
        if not t.differential and any(fnmatch.fnmatchcase(layer, p) for p in t.layers):
            return t
    return None


def impedance_candidates(board: Board, constraints: Constraints) -> list[Section]:
    nets = set(_group_nets(board, constraints))
    best: dict[tuple[str, str, float], tuple[float, int]] = {}
    for i, s in enumerate(board.segments):
        if s.net in nets:
            ln = math.hypot(s.end.x - s.start.x, s.end.y - s.start.y)
            key = (s.net, s.layer, round(s.width, 4))
            if key not in best or ln > best[key][0]:
                best[key] = (ln, i)
    out: list[Section] = []
    for (net, layer, width), (ln, i) in sorted(best.items()):
        target = _target(constraints, layer)
        ms = microstrip_from_board(board, layer, width, min(ln, SECTION_MAX_MM))
        if target is None or ms is None or ln <= 0:
            continue
        dev = abs(ms.z0 - target.target.value) / target.target.value
        s = board.segments[i]
        detail = f"closed-form Z0 {ms.z0:.1f} ohm vs target {target.target.given} (w {width:g} mm)"
        mx, my = (s.start.x + s.end.x) / 2, (s.start.y + s.end.y) / 2
        out.append(Section("impedance", net, dev, mx, my, layer, detail, ms, target))
    return out


def crosstalk_candidates(board: Board, constraints: Constraints) -> list[Section]:
    try:
        pairs = crosstalk_pairs(board, constraints)
    except SkipCheck:
        return []
    return [
        Section(
            "crosstalk",
            c.victim,
            c.estimate_pct / 100,
            c.at[0],
            c.at[1],
            c.at[2],
            f"aggressor {c.aggressor}, screen {c.estimate_pct:.1f} %",
        )
        for c in pairs
    ]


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
