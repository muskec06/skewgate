# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Check t1.back_drill: back drills that cut a layer where a track or pad of the net joins the barrel (D-284)."""

from __future__ import annotations

from dataclasses import replace

from skewgate.board.graph import net_items, touches
from skewgate.board.model import Board
from skewgate.checks.registry import CheckResult, check
from skewgate.constraints.model import Constraints
from skewgate.report import methods
from skewgate.report.model import Finding, Severity

SOURCE = "board file: the layers of the back drill (rules: docs/rules.md, D-284)"


@check("t1.back_drill", 1)
def back_drill(board: Board, constraints: Constraints) -> CheckResult:
    del constraints
    if not any(x.cut for x in (*board.vias, *board.pads)):
        return CheckResult(findings=[])
    findings: list[Finding] = []
    drilled = 0
    for net, items in sorted(net_items(board).items()):
        for item in items:
            if not item.cut or item.center is None:
                continue
            drilled += 1
            before = replace(item, layers=item.cut, cut=frozenset())
            joins = [o for o in items if o is not item and o.kind in ("track", "pad") and touches(before, o)]
            lost = [la for la in board.copper_layers if la in item.cut and any(la in o.layers for o in joins)]
            if not lost:
                continue
            pad = board.pads[item.index] if item.kind == "pad" else None
            what = f"pad {pad.refdes}.{pad.pin}" if pad else "via"
            findings.append(
                Finding(
                    rule_id="t1.back_drill",
                    method=methods.CUT_LAYER,
                    tier=1,
                    severity=Severity.ERROR,
                    subject=net,
                    x=item.center[0],
                    y=item.center[1],
                    layer=lost[0],
                    measured=float(len(lost)),
                    limit=0.0,
                    unit="layers",
                    source=SOURCE,
                    message=f"the back drill of a {what} cuts {', '.join(lost)}, where a track or pad joins it",
                )
            )
    return CheckResult(findings=findings, note=f"back-drilled vias and pads: {drilled}, {len(findings)} cut in use")
