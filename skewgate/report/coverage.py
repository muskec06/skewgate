# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""What a run did not look at (phase-20/01): skipped or failed checks, tiers not run, items a
check left out (e.g. T3 sections over the budget), group limits that a check that ran had no
value for, group net patterns that match no net on the board, and copper of group nets that the
reader does not take as drawn (D-255).

Built from the run alone, so a clean report states its own gaps; it is screening, not sign-off.
"""

from __future__ import annotations

import fnmatch
import re
from collections.abc import Iterable

from skewgate.board.model import Board
from skewgate.board.net_names import shown as as_shown
from skewgate.constraints.model import Constraints
from skewgate.constraints.packs import rates_open
from skewgate.constraints.schema import Group
from skewgate.report.model import CheckRun, Finding

# check -> the group fields of which at least one must be set for the check to judge the group
GROUP_LIMITS: dict[str, tuple[str, ...]] = {
    "t1.skew": ("max_skew", "min_skew", "max_pair_skew", "min_clock_lag", "max_clock_lag"),
    "t1.delay_range": ("min_delay", "max_delay"),
    "t2.reference_plane": ("reference",),
    "t2.via_stub": ("max_stub",),
    "t2.return_via": ("max_return_via",),
    "t2.crosstalk": ("max_crosstalk",),
}

NO_PACKAGE = "package (pad-to-die) delay not included"  # in the note of t1.skew
NAMED = 5  # nets of a line about unread copper


def _missing_limits(group: Group, ran: set[str]) -> list[str]:
    return [rule for rule, fields in GROUP_LIMITS.items() if rule in ran and not any(getattr(group, f) for f in fields)]


def _default_stack(board: Board) -> str | None:
    """KiCad fills in a stackup that nobody entered (D-257)."""
    if board.stackup is None or (sheet := board.stackup.made_up) is None:
        return None
    count = sum(s.type in ("core", "prepreg") for s in board.stackup.layers)
    return (
        f"stackup: all {count} dielectrics are {sheet.thickness:.3g} mm with er {sheet.epsilon_r}, as KiCad writes "
        "them when no stackup was entered: figures for impedance, delay and via stubs rest on it"
    )


ENTER_STACKUP = "enter it (KiCad: Board Setup > Physical Stackup)"
AMD = re.compile(r"(artix|kintex|virtex|spartan|zynq)|7series|ultrascale|versal")  # families of the packs
FILL_ZONES = "fill the zones (KiCad: key B) and save the board"


def missing_input(
    board: Board, constraints: Constraints, runs: Iterable[CheckRun], findings: Iterable[Finding] = ()
) -> list[str]:
    """What the file does not hold though checks with limits need it: for the head of the report, where "0 error" would
    otherwise pass for a result (D-310)."""
    by_id = {r.rule_id: r for r in runs}
    groups = constraints.spec.groups
    out: list[str] = []
    skew = by_id.get("t1.skew")
    if skew and skew.status == "skipped" and "stackup" in (skew.reason or "") and groups:
        out.append(f"t1.skew did not run on {len(groups)} group(s): the board has no usable stackup; {ENTER_STACKUP}")
    if "t2.impedance" in by_id and constraints.spec.impedance:
        if board.stackup is None:
            out.append(f"t2.impedance did not run: the board has no stackup; {ENTER_STACKUP}")
        elif board.stackup.made_up is not None:
            out.append(f"t2.impedance does not judge: the stackup is the one KiCad fills in itself; {ENTER_STACKUP}")
    if skew and skew.findings and NO_PACKAGE in (skew.note or ""):
        for f in constraints.spec.fpga:
            if AMD.match(f.family):
                out.append(
                    f"package delays of {f.refdes}: AMD's skew limits count them (UG586, UG583, UG933), so "
                    f"{skew.findings} t1 finding(s) may change; in Vivado `link_design -part <part>`, "
                    "`write_csv <file>`, then fpga: package_delays: <file>"
                )
    skews = [f for f in findings if f.rule_id == "t1.skew"]
    for rate in rates_open(constraints) if skews else ():
        if could := sum(map(rate.could_pass, skews)):
            out.append(
                f"data rate of the memory: the {rate.pack} limits are those for the highest rate, and {could} of "
                f"{len(skews)} t1.skew finding(s) are within what {rate.document.split(' ')[1]} allows at some lower "
                f"rate; give the rates in Mb/s, data_rate: {{{rate.pack}: {{fpga: <rated>, memory: <rated>, "
                "actual: <used>}}"
            )
    planes = by_id.get("t2.reference_plane")
    if planes and planes.status == "ok" and board.zones and all(zone.fills is None for zone in board.zones):
        out.append(f"t2.reference_plane saw outlines only: no zone is filled, so no gap can show; {FILL_ZONES}")
    return out


def not_checked(board: Board, constraints: Constraints, tiers: Iterable[int], runs: Iterable[CheckRun]) -> list[str]:
    """One line per gap, in a fixed order (deterministic)."""
    runs = sorted(runs, key=lambda r: (r.tier, r.rule_id))
    out = [f"{r.rule_id} (T{r.tier}): {r.status}, {r.reason}" for r in runs if r.status != "ok"]
    missing = [t for t in (1, 2, 3) if t not in set(tiers)]
    if missing:
        out.append(f"tiers not run: {', '.join(map(str, missing))}")
    for r in runs:
        out.extend(r.not_checked)
    ran = {r.rule_id for r in runs if r.status == "ok"}
    names = [n.name for n in board.nets]
    for g in constraints.spec.groups:
        rules = _missing_limits(g, ran)
        if rules:
            out.append(f"group {g.name}: no limit for {', '.join(rules)}")
        for pattern in g.nets:
            if not any(fnmatch.fnmatchcase(n, pattern) for n in names):
                other = any(n != as_shown(n) and fnmatch.fnmatchcase(as_shown(n), pattern) for n in names)
                hint = "; put * for its special characters, which KiCad stores as words" if other else ""
                out.append(f"group {g.name}: net pattern {pattern} matches no net on the board{hint}")
    if (line := _default_stack(board)) is not None:
        out.append(line)
    if board.unknown_planes:
        planes = ", ".join(f"{la} ({board.layer_aliases.get(la, la)})" for la in board.unknown_planes)
        out.append(
            f"board file: planes whose net the file does not give: {planes}; no gap in them and no net open there is "
            "judged"
        )
    if board.adopted:
        out.append(
            f"board file: copper areas without a net, taken as the net whose vias alone stand in them: "
            f"{'; '.join(board.adopted)}"
        )
    tracks = sum(s.net is not None for s in board.segments)
    if tracks and not any(p.net for p in board.pads):
        out.append(
            f"board file: {tracks} tracks have a net but no pad has a net: open nets, lengths and skew say nothing"
        )
    patterns = [p for g in constraints.spec.groups for p in g.nets]
    for what, nets in board.unread.items():
        mine = [n for n in nets if any(fnmatch.fnmatchcase(n, p) for p in patterns)]
        if mine:
            shown = ", ".join(mine[:NAMED]) + (f", +{len(mine) - NAMED} more" if len(mine) > NAMED else "")
            out.append(f"board file: {what} on {len(mine)} group net(s): {shown}")
    return out
