# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Which skew limits KiCad measures the way t1.skew does on a given board (phase-33/03, D-166).

KiCad takes the whole routed net plus its pads' own die delay, and compares every net of a rule with the
longest one. A group is left to skewgate where that is another quantity: a net with more pads than the
two endpoints, a path through net ties, or package delays that are not on the pads."""

from __future__ import annotations

from collections import Counter

from skewgate.board.length import net_lengths
from skewgate.board.model import Board
from skewgate.checks.t1.skew import matched_nets, package_delays, reference_nets
from skewgate.constraints.kicad_dru import SkewSet
from skewgate.constraints.model import Constraints
from skewgate.constraints.pairs import complement

KICAD_PAIR_ENDS = ("P", "N", "+", "-")  # tried with kicad-cli 10.0.9: _T/_C is no pair for KiCad


def _package(end: str, package: dict[str, dict[str, float]]) -> float:
    ref, _, pin = end.partition(".")
    return package.get(ref, {}).get(pin, 0.0)


def skew_sets(board: Board, constraints: Constraints) -> dict[str, SkewSet]:
    """Per group with a skew limit: its nets with the reference nets, and what keeps KiCad from holding it."""
    spec = constraints.spec
    names = {n.name for n in board.nets}
    pads = Counter(p.net for fp in board.footprints for p in fp.pads if p.net)
    package = package_delays(constraints, board)
    outside = {f.refdes for f in spec.fpga if f.package_delays or f.die_length_ps_per_mm is not None}
    matched = matched_nets(board, constraints)
    out: dict[str, SkewSet] = {}
    for g in spec.groups:
        if g.max_skew is None and g.max_pair_skew is None:
            continue
        ends = spec.endpoints_for(g.name)
        refs = tuple(sorted(reference_nets([g.model_copy(update={"clock": None})], names)))
        nets = sorted({*matched[g.name], *refs})
        obstacle: str | None = None
        for r in net_lengths(board, nets, ends):
            if r.ties:
                obstacle = f"{r.net} is measured through net ties"
            elif ends is not None and pads[r.net] != 2:
                obstacle = f"{r.net} has {pads[r.net]} pads, KiCad measures the whole net"
            elif any(_package(e, package) for e in r.ends if e.partition(".")[0] in outside):
                obstacle = f"the package delay of {r.net} is not on its pad (die delay)"
            if obstacle:
                break
        ends_ok = all(n.endswith(KICAD_PAIR_ENDS) for n in nets if complement(n) in nets)
        out[g.name] = SkewSet(tuple(nets), refs, obstacle, ends_ok)
    return out
