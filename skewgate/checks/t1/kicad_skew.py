# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Which delay limits KiCad measures the way t1.skew does on a given board (phase-33/03, D-166).

KiCad takes the whole routed net plus its pads' own die delay, and compares every net of a rule with the
longest one. A group is left to skewgate where that is another quantity: a net with more pads than the
two endpoints, a path through net ties, or package delays that are not on the pads. The last one
also keeps delay windows from becoming rules, and all of them in Altium (D-169)."""

from __future__ import annotations

from collections import Counter

from skewgate.board.length import net_lengths
from skewgate.board.model import Board
from skewgate.checks.t1.skew import matched_nets, missing_package_files, package_delays, reference_nets
from skewgate.constraints.kicad_dru import SkewSet
from skewgate.constraints.model import Constraints
from skewgate.constraints.pairs import complement

KICAD_PAIR_ENDS = ("P", "N", "+", "-")  # tried with kicad-cli 10.0.9: _T/_C is no pair for KiCad


def _package(end: str, package: dict[str, dict[str, float]]) -> float:
    ref, _, pin = end.partition(".")
    return package.get(ref, {}).get(pin, 0.0)


AS_STRIPLINE = "its limits count track on outer layers as shorter than it is"


def skew_sets(board: Board, constraints: Constraints) -> dict[str, SkewSet]:
    """Per group with a delay limit: its nets with the reference nets, and what keeps KiCad from holding it."""
    spec = constraints.spec
    names = {n.name for n in board.nets}
    pads = Counter(p.net for fp in board.footprints for p in fp.pads if p.net)
    package = package_delays(constraints, board)
    absent = {f.refdes: f.package_delays for f in spec.fpga if f.package_delays in missing_package_files(constraints)}
    outside = {f.refdes for f in spec.fpga if f.package_delays or f.die_length_ps_per_mm is not None}
    matched = matched_nets(board, constraints)
    out: dict[str, SkewSet] = {}
    for g in spec.groups:
        if all(limit is None for limit in (g.max_skew, g.max_pair_skew, g.min_delay, g.max_delay)):
            continue
        ends = spec.endpoints_for(g.name)
        refs = tuple(sorted(reference_nets([g.model_copy(update={"clock": None})], names)))
        nets = sorted({*matched[g.name], *refs})
        # KiCad adds the pads' die length itself when a rule is in mm; delays of the package matter in ps alone
        in_ps = any(x is not None and x.unit == "ps" for x in (g.max_skew, g.max_pair_skew, g.min_delay, g.max_delay))
        obstacle: str | None = None
        trace: str | None = None
        off_pads: str | None = AS_STRIPLINE if g.microstrip_factor is not None else None
        for r in net_lengths(board, nets, ends):
            on = [e.partition(".")[0] for e in r.ends]
            if g.trace_only and r.die_mm:
                trace = "the limit is for the trace alone, and KiCad adds the die length of the pads"
            if not in_ps:
                pass
            elif gone := next((absent[ref] for ref in on if ref in absent), None):
                off_pads = off_pads or f"the package delay file {gone} does not exist"
            elif any(_package(e, package) for e, ref in zip(r.ends, on, strict=True) if ref in outside):
                off_pads = off_pads or f"the package delay of {r.net} is not on its pad (die delay)"
            if obstacle:
                continue
            if r.ties:
                obstacle = f"{r.net} is measured through {', '.join(r.ties)}"
            elif ends is not None and pads[r.net] != 2:
                obstacle = f"{r.net} has {pads[r.net]} pads, KiCad measures the whole net"
        ends_ok = all(n.endswith(KICAD_PAIR_ENDS) for n in nets if complement(n, nets) in nets)
        out[g.name] = SkewSet(tuple(nets), refs, off_pads or obstacle, ends_ok, off_pads, trace)
    return out
