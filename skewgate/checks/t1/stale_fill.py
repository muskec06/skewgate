# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Check t1.stale_fill: copper of one net inside the zone fill of another (D-207).

KiCad keeps every fill clear of other nets, so a track, via or pad centre inside a foreign fill means that the board
was changed after the last fill, or that two nets are shorted. The checks that read planes rest on these fills (D-203).
A fill that became too small, because copper was removed or moved away, cannot be told from the file.
"""

from __future__ import annotations

from collections import defaultdict

import numpy as np

from skewgate.board.model import Board
from skewgate.board.planes import Planes
from skewgate.board.samples import track_points
from skewgate.checks.registry import CheckResult, SkipCheck, check
from skewgate.constraints.model import Constraints
from skewgate.report import methods
from skewgate.report.model import Finding, Severity

SOURCE = "KiCad zone fills keep clear of other nets"
type Item = tuple[str, int, str]  # kind, number, net


def _items(board: Board) -> dict[str, tuple[list[tuple[float, float]], list[Item]]]:
    """Layer -> points and the item that each belongs to."""
    copper = board.copper_layers
    order = {name: i for i, name in enumerate(copper)}
    out: dict[str, tuple[list[tuple[float, float]], list[Item]]] = defaultdict(lambda: ([], []))

    def add(layer: str, x: float, y: float, item: Item) -> None:
        out[layer][0].append((x, y))
        out[layer][1].append(item)

    for i, v in enumerate(board.vias):
        lo, hi = sorted(order.get(name, 0) for name in v.layers)
        for layer in copper[lo : hi + 1]:
            add(layer, v.position.x, v.position.y, ("via", i, v.net or ""))
    for i, p in enumerate(board.pads):
        for layer in p.layers:
            if layer in order:
                add(layer, p.position.x, p.position.y, ("pad", i, p.net or ""))
    n = 0
    for net, tracks in track_points(board).items():
        for t in tracks:
            n += 1
            for x, y in t.points.tolist():
                add(t.layer, x, y, ("track", n, net))
    return out


@check("t1.stale_fill", 1)
def stale_fill(board: Board, constraints: Constraints) -> CheckResult:
    del constraints
    nets = sorted({z.net for z in board.zones if z.net and z.fills})
    if not nets:
        raise SkipCheck("no zone fills in the board file")
    planes = Planes(board, nets)
    findings: list[Finding] = []
    for layer, (points, items) in _items(board).items():
        at = np.asarray(points, dtype=np.float64)
        for net in nets:
            hit = [k for k in np.flatnonzero(planes.over(at, [net], [layer])).tolist() if items[k][2] != net]
            if not hit:
                continue
            inside = {items[k] for k in hit}
            kind, _, other = items[hit[0]]
            findings.append(
                Finding(
                    rule_id="t1.stale_fill",
                    method=methods.IN_FOREIGN_FILL,
                    tier=1,
                    severity=Severity.ERROR,
                    subject=net,
                    x=round(points[hit[0]][0], 3),
                    y=round(points[hit[0]][1], 3),
                    layer=layer,
                    measured=float(len(inside)),
                    limit=0.0,
                    unit="items",
                    source=SOURCE,
                    message=(
                        f"{len(inside)} track(s), via(s) or pad(s) of other nets inside the {net} fill on {layer}, "
                        f"first a {kind} of {other or 'no net'}; the board was changed after the last fill, "
                        "or nets are shorted: "
                        "refill the zones in KiCad (B), save and run again"
                    ),
                )
            )
    return CheckResult(findings, note=f"zone fills: {len(findings)} with copper of other nets inside")
