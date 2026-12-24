# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Check t2.via_stub: unused via barrel beyond the outermost layers a net uses at the via.

Stub length follows D-023 (copper center to copper center, skewgate.board.delay).
Backdrilling is not modelled: a backdrilled via is reported like any other.
"""

from __future__ import annotations

import fnmatch

from skewgate.board.delay import StackupDelays
from skewgate.board.graph import Item, net_items, touching_pairs
from skewgate.board.model import Board
from skewgate.checks.registry import SkipCheck, check
from skewgate.constraints.model import Constraints
from skewgate.report import methods
from skewgate.report.model import Finding, Severity


def via_stubs(
    board: Board,
    net: str,
    by_net: dict[str, list[Item]] | None = None,
    delays: StackupDelays | None = None,
) -> list[tuple[int, tuple[str, str], tuple[str, ...], float]]:
    """(via index, span, layers used at the via, longest stub mm) for each via of a net.

    `by_net` (net_items of the board) and `delays` can be passed in when many nets are checked,
    so they are built once per board (phase-17/03)."""
    items = (by_net if by_net is not None else net_items(board)).get(net, [])
    copper = list(board.copper_layers)
    delays = delays if delays is not None else StackupDelays(board)
    used: dict[int, set[str]] = {i: set() for i, it in enumerate(items) if it.kind == "via"}
    for i, j in touching_pairs(items):
        for v, other in ((i, j), (j, i)):
            if v in used and items[other].kind in ("track", "pad"):
                used[v] |= items[v].layers & items[other].layers
    out: list[tuple[int, tuple[str, str], tuple[str, ...], float]] = []
    for idx, layers in used.items():
        via = board.vias[items[idx].index]
        top, bottom = sorted(via.layers, key=copper.index)
        if not layers:
            continue  # unconnected via: an open-net matter, not a stub
        hi, lo = min(layers, key=copper.index), max(layers, key=copper.index)
        stub = max(delays.via_length(top, hi) or 0.0, delays.via_length(lo, bottom) or 0.0)
        out.append((items[idx].index, (top, bottom), tuple(sorted(layers, key=copper.index)), stub))
    return out


@check("t2.via_stub", 2)
def via_stub(board: Board, constraints: Constraints) -> list[Finding]:
    groups = [g for g in constraints.spec.groups if g.max_stub is not None]
    if not groups:
        raise SkipCheck("no group has max_stub")
    findings: list[Finding] = []
    names = sorted(n.name for n in board.nets)
    by_net, delays = net_items(board), StackupDelays(board)
    for g in groups:
        assert g.max_stub is not None
        for net in (n for n in names if any(fnmatch.fnmatchcase(n, p) for p in g.nets)):
            for index, span, layers, stub in via_stubs(board, net, by_net, delays):
                if stub <= g.max_stub.value + 1e-9:
                    continue
                via = board.vias[index]
                findings.append(
                    Finding(
                        rule_id="t2.via_stub",
                        group=g.name,
                        method=methods.VIA_STUB,
                        tier=2,
                        severity=Severity.ERROR,
                        subject=net,
                        x=via.position.x,
                        y=via.position.y,
                        layer=span[0],
                        measured=round(stub, 4),
                        limit=round(g.max_stub.value, 4),
                        unit="mm",
                        source=str(g.max_stub.source),
                        message=(
                            f"group {g.name}: via {span[0]}-{span[1]} used on {', '.join(layers)}; "
                            f"stub {stub:.3f} mm, limit {g.max_stub.given}; backdrill not modelled"
                        ),
                    )
                )
    return findings
