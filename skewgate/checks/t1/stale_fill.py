# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Check t1.stale_fill: copper of one net inside the zone fill of another (D-207).

KiCad keeps every fill clear of other nets, so a track, via or pad centre inside a foreign fill means that the board
was changed after the last fill, or that two nets are shorted. The checks that read planes rest on these fills (D-203).
A fill that became too small, because copper was removed or moved away, cannot be told from the file.
"""

from __future__ import annotations

from skewgate.board.foreign import foreign_copper
from skewgate.board.model import Board
from skewgate.checks.registry import CheckResult, SkipCheck, check
from skewgate.constraints.model import Constraints
from skewgate.report import methods
from skewgate.report.model import Finding, Severity

SOURCE = "KiCad zone fills keep clear of other nets"


@check("t1.stale_fill", 1)
def stale_fill(board: Board, constraints: Constraints) -> CheckResult:
    del constraints
    if not any(z.net and z.fills for z in board.zones):
        raise SkipCheck("no zone fills in the board file")
    findings: list[Finding] = []
    for f in foreign_copper(board):
        findings.append(
            Finding(
                rule_id="t1.stale_fill",
                method=methods.IN_FOREIGN_FILL,
                tier=1,
                severity=Severity.ERROR,
                subject=f.net,
                x=round(f.x, 3),
                y=round(f.y, 3),
                layer=f.layer,
                measured=float(len(f.items)),
                limit=0.0,
                unit="items",
                source=SOURCE,
                message=(
                    f"{len(f.items)} track(s), via(s) or pad(s) of other nets inside the {f.net} fill on {f.layer}, "
                    f"first a {f.first[0]} of {f.first[2] or 'no net'}; the board was changed after the last fill, "
                    "or nets are shorted: refill the zones (KiCad: B), save or export and run again"
                ),
            )
        )
    return CheckResult(findings, note=f"zone fills: {len(findings)} with copper of other nets inside")
