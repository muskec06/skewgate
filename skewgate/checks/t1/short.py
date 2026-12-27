# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Check t1.short: tracks, vias and pads of two nets that overlap on a layer (D-277).

KiCad's DRC finds these on KiCad files; files of other tools have no DRC here. Fills are t1.stale_fill's. Copper without
a net joins the nets that it touches (D-285)."""

from __future__ import annotations

from skewgate.board.model import Board
from skewgate.board.shorts import Short, drilled, shorts
from skewgate.checks.registry import CheckResult, check
from skewgate.constraints.model import Constraints
from skewgate.report import methods
from skewgate.report.model import Finding, Severity

DRILLED = 10  # through vias with another net's track in their hole, from which the file is doubted as a whole
SOURCE = "copper of two nets does not touch unless a net tie joins them"


def _message(s: Short) -> str:
    (a, b), (one, two) = s.nets, s.what
    lone = f"; {s.lone} has one pad only: harmless when that pin is not connected inside the part"
    if s.through is None:
        text = f"{one} of {a} and {two} of {b} overlap by {s.depth:.3f} mm on {s.layer}"
        text += f", {s.count} pairs of items at this place" if s.count > 1 else ""
        return text + (lone if s.lone else "; the nets are shorted unless this is a net tie")
    text = f"copper without a net ({s.through}) on {s.layer} joins {one} of {a} and {two} of {b}, by {s.depth:.3f} mm"
    if s.jumper:
        return f"{text}; {s.jumper} joins its own pads with it: meant for a closed solder jumper or an antenna"
    return text + (lone if s.lone else "; the nets are shorted")


@check("t1.short", 1)
def short(board: Board, constraints: Constraints) -> CheckResult:
    del constraints
    found, unknown = shorts(board)
    # a file that does not mark net ties has them, and closed jumpers, as a shape between two pads of one part
    told = [s for s in found if board.marks_net_ties or not s.jumper]
    findings = [
        Finding(
            rule_id="t1.short",
            method=methods.COPPER_OVERLAP,
            tier=1,
            severity=Severity.WARNING if s.lone or s.jumper else Severity.ERROR,
            subject=s.nets[0],
            x=round(s.at[0], 3),
            y=round(s.at[1], 3),
            layer=s.layer,
            measured=round(s.depth, 3),
            limit=0.0,
            unit="mm",
            source=SOURCE,
            message=_message(s),
        )
        for s in told
    ]
    note = f"copper of two nets: {len(findings)} place(s) that touch or overlap"
    if len(told) < len(found):
        ties = ", ".join(sorted({s.jumper for s in found if s.jumper}))
        note += f"; {len(found) - len(told)} pair(s) of nets joined between pads of one part, taken as meant: {ties}"
    if unknown:
        note += f"; {unknown} pad(s) left out, their shape is not known"
    doubt: tuple[str, ...] = ()
    if sum(any(w.startswith("via") for w in s.what) for s in told) >= DRILLED and (n := drilled(board)) >= DRILLED:
        doubt = (
            f"kinds of the vias: {n} through vias have a track of another net in their hole, which no built board has. "
            "A converter may have made blind and buried vias into through vias (kicad-cli does so with Allegro files); "
            "then t1.short, t1.stale_fill and t2.via_stub findings at vias say nothing about the board",
        )
    return CheckResult(findings, note=note, not_checked=doubt)
