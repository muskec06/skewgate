# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Check t2.via_stub: unused via barrel beyond the outermost layers a net uses at the via.

Stub length follows D-023 (copper center to copper center, skewgate.board.delay).
The barrel of a back-drilled via ends at the last layer that the drill cuts, the depth that KiCad gives to its drill
files; what is left beyond the layer in use counts up to there (D-284).
"""

from __future__ import annotations

import fnmatch

from skewgate.board.delay import StackupDelays
from skewgate.board.graph import Item, net_items, touching_pairs
from skewgate.board.model import Board
from skewgate.checks.registry import LISTED, CheckResult, SkipCheck, check
from skewgate.constraints.model import Constraints
from skewgate.report import methods
from skewgate.report.margins import up_to
from skewgate.report.model import Finding, Margin, Severity
from skewgate.sim.stub import stub_resonance_hz

NO_THICKNESS = "the board file gives no thickness for the layers (no stackup)"


def via_stubs(
    board: Board,
    net: str,
    by_net: dict[str, list[Item]] | None = None,
    delays: StackupDelays | None = None,
) -> list[tuple[int, tuple[str, str], tuple[str, ...], float]]:
    """(via index, span of what a back drill leaves, layers used at the via, longest stub mm) for each via of a net.

    `by_net` (net_items of the board) and `delays` can be passed in when many nets are checked,
    so they are built once per board (phase-17/03)."""
    items = (by_net if by_net is not None else net_items(board)).get(net, [])
    copper = list(board.copper_layers)
    delays = delays if delays is not None else StackupDelays(board)
    used: dict[int, set[str]] = {i: set() for i, it in enumerate(items) if it.kind == "via"}
    for i, j in touching_pairs(items, zones=False):
        for v, other in ((i, j), (j, i)):
            if v in used and items[other].kind in ("track", "pad"):
                used[v] |= items[v].layers & items[other].layers
    out: list[tuple[int, tuple[str, str], tuple[str, ...], float]] = []
    for idx, layers in used.items():
        via = board.vias[items[idx].index]
        top, bottom = sorted(via.layers, key=copper.index)
        if not layers:
            continue  # unconnected via: an open-net matter, not a stub
        if via.cut:  # the barrel ends between the last layer left and the next one: taken as at that one
            left = sorted(copper.index(la) for la in items[idx].layers)
            top = copper[max(left[0] - 1, copper.index(top))]
            bottom = copper[min(left[-1] + 1, copper.index(bottom))]
        hi, lo = min(layers, key=copper.index), max(layers, key=copper.index)
        stub = max(delays.via_length(top, hi) or 0.0, delays.via_length(lo, bottom) or 0.0)
        out.append((items[idx].index, (top, bottom), tuple(sorted(layers, key=copper.index)), stub))
    return out


def unmeasured(delays: StackupDelays, span: tuple[str, str], used: tuple[str, ...]) -> bool:
    """Whether the board file gives no thickness for an unused end of the barrel: via_stubs counts such an end as 0."""
    return delays.via_length(span[0], used[0]) is None or delays.via_length(used[-1], span[1]) is None


def stub_span(delays: StackupDelays, span: tuple[str, str], used: tuple[str, ...]) -> tuple[str, str]:
    """The unused end of the barrel that is the stub: the longer one, the upper of two equal ones."""
    up = (delays.via_length(span[0], used[0]) or 0.0, (span[0], used[0]))
    down = (delays.via_length(used[-1], span[1]) or 0.0, (used[-1], span[1]))
    return up[1] if up[0] >= down[0] else down[1]


def longest_stubs(board: Board, constraints: Constraints) -> str | None:
    """The LISTED longest stubs of all groups' nets, for constraints without max_stub (D-251). Each net counts with its
    longest; nets whose stub is the same piece of barrel share an entry."""
    patterns = [p for g in constraints.spec.groups for p in g.nets]
    names = sorted(n.name for n in board.nets if any(fnmatch.fnmatchcase(n.name, p) for p in patterns))
    by_net, delays = net_items(board), StackupDelays(board)
    vias = with_stub = unknown = 0
    same: dict[tuple[float, tuple[str, str], bool], list[tuple[str, int]]] = {}
    for net in names:
        stubs = via_stubs(board, net, by_net, delays)
        vias += len(stubs)
        with_stub += sum(s[3] > 0 for s in stubs)
        unknown += sum(unmeasured(delays, span, used) for _, span, used, _ in stubs)
        if stubs:
            index, span, used, stub = max(stubs, key=lambda s: (s[3], -s[0]))
            if stub > 0:
                key = (round(stub, 3), stub_span(delays, span, used), len(used) == 1)
                same.setdefault(key, []).append((net, index))
    if not vias:
        return None
    if unknown and not with_stub:
        return f"via stubs not measured: {NO_THICKNESS}, needed for {unknown} of {vias} vias on group nets"
    rows: list[str] = []
    for (stub, end, dead), nets in sorted(same.items(), key=lambda kv: (-kv[0][0], kv[1][0]))[:LISTED]:
        diel, at = delays.dielectric_between(*end), board.vias[nets[0][1]].position
        wave = f", quarter wave at {stub_resonance_hz(stub, diel[1]) / 1e9:.0f} GHz" if diel and diel[1] else ""
        others = f" and {len(nets) - 1} more nets" if len(nets) > 1 else ""
        way = ", a via used on one layer alone" if dead else ""
        rows.append(f"{stub:.2f} mm ({end[0]} to {end[1]}{wave}{way}) on {nets[0][0]} at {at.x:.1f}/{at.y:.1f}{others}")
    head = f"via stubs without a limit, not judged: {with_stub} of {vias} vias on group nets have one"
    head += f", {unknown} not measured ({NO_THICKNESS})" if unknown else ""
    return head + (f"; longest per net: {', '.join(rows)}" if rows else "")


@check("t2.via_stub", 2)
def via_stub(board: Board, constraints: Constraints) -> CheckResult:
    groups = [g for g in constraints.spec.groups if g.max_stub is not None]
    if not groups:
        raise SkipCheck("no group has max_stub", longest_stubs(board, constraints))
    findings: list[Finding] = []
    gaps: list[str] = []
    margins: list[Margin] = []
    vias = unknown = 0
    names = sorted(n.name for n in board.nets)
    by_net, delays = net_items(board), StackupDelays(board)
    for g in groups:
        assert g.max_stub is not None
        open_ends = 0
        rows: list[tuple[float, str]] = []
        for net in (n for n in names if any(fnmatch.fnmatchcase(n, p) for p in g.nets)):
            for index, span, layers, stub in via_stubs(board, net, by_net, delays):
                vias += 1
                open_ends += unmeasured(delays, span, layers)
                rows.append((stub, net))
                if stub <= g.max_stub.value + 1e-9:
                    continue
                via = board.vias[index]
                drilled = f" back-drilled on {', '.join(via.cut)}" if via.cut else ""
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
                            f"group {g.name}: via {'-'.join(via.layers)}{drilled} used on {', '.join(layers)}; "
                            f"stub {stub:.3f} mm, limit {g.max_stub.given}"
                        ),
                    )
                )
        if rows and not open_ends:
            margins.append(up_to("t2.via_stub", g.name, rows, g.max_stub.value, "mm"))
        unknown += open_ends
        if open_ends:
            gaps.append(f"t2.via_stub: group {g.name}: {open_ends} vias not measured, {NO_THICKNESS}")
    if unknown and unknown == vias:
        raise SkipCheck(f"{NO_THICKNESS}, no via stub can be measured")
    return CheckResult(findings, not_checked=tuple(gaps), margins=tuple(margins))
