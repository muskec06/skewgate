# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Check t1.open_net: nets whose pads fall into more than one connected island."""

from __future__ import annotations

from skewgate.board.graph import NetGraph, connectivity
from skewgate.board.model import Board, Pad
from skewgate.checks.registry import CheckResult, check
from skewgate.constraints.model import Constraints
from skewgate.report import methods
from skewgate.report.model import Finding, Severity

SOURCE = "netlist: pads of one net must connect (rules: skewgate/board/graph.py)"


def _beyond_doubt(graph: NetGraph, board: Board, islands: list[list[Pad]]) -> list[list[Pad]]:
    """The islands with those as one that reach a plane whose net the file does not give (D-260)."""
    planes = set(board.unknown_planes)
    if not planes:
        return islands
    pads = board.pads
    reach = {
        id(pads[graph.items[i].index])
        for isl in graph.islands
        if any(planes & graph.items[i].layers for i in isl)
        for i in isl
        if graph.items[i].kind == "pad"
    }
    one = [p for isl in islands if id(isl[0]) in reach for p in isl]
    return ([one] if one else []) + [isl for isl in islands if id(isl[0]) not in reach]


@check("t1.open_net", 1)
def open_net(board: Board, constraints: Constraints) -> CheckResult:
    del constraints
    findings: list[Finding] = []
    complete = unknown = 0
    for graph in connectivity(board):
        islands = graph.pad_islands(board)
        if sum(len(isl) for isl in islands) < 2:
            continue  # a single pad is not a connection
        if len(islands) == 1:
            complete += 1
            continue
        islands = _beyond_doubt(graph, board, islands)
        if len(islands) == 1:
            unknown += 1
            continue
        first_off = islands[1][0]  # a pad outside the largest island
        names = " | ".join(f"{isl[0].refdes}.{isl[0].pin}" for isl in islands)
        layer = first_off.layers[0] if first_off.layers else None
        findings.append(
            Finding(
                rule_id="t1.open_net",
                method=methods.CONNECTIVITY,
                tier=1,
                severity=Severity.ERROR,
                subject=graph.net,
                x=first_off.position.x,
                y=first_off.position.y,
                layer=layer,
                measured=float(len(islands)),
                limit=1.0,
                unit="islands",
                source=SOURCE,
                message=f"{len(islands)} islands, one pad each: {names}",
            )
        )
    note = f"connections: {complete} complete, {len(findings)} open"
    if unknown:
        note += (
            f", {unknown} not judged: they may be joined on {', '.join(board.unknown_planes)}, a plane without a net"
        )
    return CheckResult(findings=findings, note=note)
