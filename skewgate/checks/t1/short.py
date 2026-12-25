# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Check t1.short: tracks, vias and pads of two nets that overlap on a layer (D-277).

KiCad's DRC finds these on KiCad files; files of other tools have no DRC here. Fills are t1.stale_fill's."""

from __future__ import annotations

from skewgate.board.model import Board
from skewgate.board.shorts import OVERLAP_MM, shorts
from skewgate.checks.registry import CheckResult, check
from skewgate.constraints.model import Constraints
from skewgate.report import methods
from skewgate.report.model import Finding, Severity

SOURCE = "copper of two nets does not touch unless a net tie joins them"


@check("t1.short", 1)
def short(board: Board, constraints: Constraints) -> CheckResult:
    del constraints
    found, unknown = shorts(board)
    findings = [
        Finding(
            rule_id="t1.short",
            method=methods.COPPER_OVERLAP,
            tier=1,
            severity=Severity.WARNING if s.lone else Severity.ERROR,
            subject=s.nets[0],
            x=round(s.at[0], 3),
            y=round(s.at[1], 3),
            layer=s.layer,
            measured=round(s.depth, 3),
            limit=0.0,
            unit="mm",
            source=SOURCE,
            message=(
                f"{s.what[0]} of {s.nets[0]} and {s.what[1]} of {s.nets[1]} overlap by {s.depth:.3f} mm on {s.layer}"
                + (f", {s.count} pairs of items at this place" if s.count > 1 else "")
                + (
                    f"; {s.lone} has one pad only: harmless when that pin is not connected inside the part"
                    if s.lone
                    else "; the nets are shorted unless this is a net tie"
                )
            ),
        )
        for s in found
    ]
    note = f"copper of two nets: {len(findings)} place(s) that overlap by {OVERLAP_MM} mm or more"
    if unknown:
        note += f"; {unknown} pad(s) left out, their shape is not known"
    return CheckResult(findings, note=note)
