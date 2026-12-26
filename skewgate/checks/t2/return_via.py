# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Check t2.return_via: a return-path via where a group net changes its reference plane (D-089).

For each via of a group with `reference` and `max_return_via`, the first and last copper layer
the net uses at the via (as t2.via_stub) are its start and end layers. The reference planes of a
layer are the adjacent copper layers with a zone of a `reference` net whose outline covers the
via. When start and end share a reference layer, the return current stays on it: no via needed.
Otherwise a via of a net that both sides share, spanning one reference layer of each side, must
lie within `max_return_via` (centre to centre). Transitions whose sides have no common net
(e.g. GND to VDD) need a stitching capacitor, which is not checked here; they are counted in the
note, as are vias with a side over no reference zone (t2.reference_plane reports those).
The planes are the fills of the board file, else the zone outlines (D-203); a return via
counts where it meets both planes. Every finding cites the group's `max_return_via` source.
"""

from __future__ import annotations

import fnmatch
import math
from collections.abc import Iterator
from dataclasses import dataclass, field

import numpy as np

from skewgate.board.delay import StackupDelays
from skewgate.board.graph import net_items
from skewgate.board.model import Board, Via
from skewgate.board.planes import FILLED, OUTLINES, Planes
from skewgate.checks.registry import LISTED, CheckResult, SkipCheck, check
from skewgate.checks.t2.via_stub import via_stubs
from skewgate.constraints.model import Constraints
from skewgate.constraints.schema import Group
from skewgate.report import methods
from skewgate.report.margins import up_to
from skewgate.report.model import Finding, Severity

NOTE = "stitching capacitors between plane nets not checked"


class _Vias:
    """What the planes of the reference nets look like at the board's vias: rows of `board.vias`. The planes are looked
    at around the vias of `signals` alone, and joins at the vias of the plane's own net."""

    def __init__(self, board: Board, nets: tuple[str, ...], signals: set[str]) -> None:
        self.copper = list(board.copper_layers)
        self.planes = Planes(board, nets)
        at = np.asarray([(v.position.x, v.position.y) for v in board.vias], dtype=np.float64).reshape(-1, 2)
        layers = sorted({layer for z in board.zones if z.net in nets for layer in z.layers} & set(self.copper))
        mine = np.asarray([v.net in signals for v in board.vias], dtype=np.bool_)
        self.plane = {(n, la): np.zeros(len(at), dtype=np.bool_) for n in nets for la in layers}
        self.joined = {k: v.copy() for k, v in self.plane.items()}
        for n, la in self.plane:
            own = np.asarray([v.net == n for v in board.vias], dtype=np.bool_)
            self.plane[n, la][mine] = self.planes.around(at[mine], n, la)
            size = np.asarray([v.diameter(la) / 2 for v in board.vias if v.net == n], dtype=np.float64)
            self.joined[n, la][own] = self.planes.joins(at[own], size, n, la)
            self.joined[n, la] &= np.asarray([la not in v.cut for v in board.vias], dtype=np.bool_)

    def refs(self, layer: str, via: int) -> dict[str, set[str]]:
        """Reference layer -> nets with a plane around the via on the copper layers next to `layer`."""
        i = self.copper.index(layer)
        near = [self.copper[j] for j in (i - 1, i + 1) if 0 <= j < len(self.copper)]
        out: dict[str, set[str]] = {}
        for (net, on), there in self.plane.items():
            if on in near and there[via]:
                out.setdefault(on, set()).add(net)
        return out


def _spans(board: Board, via: Via, a: str, b: str) -> bool:
    copper = list(board.copper_layers)
    lo, hi = sorted((copper.index(via.layers[0]), copper.index(via.layers[1])))
    return all(lo <= copper.index(x) <= hi for x in (a, b))


@dataclass(frozen=True)
class _Change:
    """A via at which a net changes its reference plane; `best`: distance to the nearest return via, inf for none."""

    net: str
    at: tuple[float, float]
    used: tuple[str, ...]
    start: dict[str, set[str]]
    end: dict[str, set[str]]
    shared: set[str]
    best: float


@dataclass
class _Counts:
    checked: int = 0
    other_net: int = 0
    no_plane: int = 0
    filled: list[bool] = field(default_factory=list[bool])

    def note(self, verb: str = "checked") -> str:
        note = f"return vias: {self.checked} reference changes {verb}"
        if self.other_net:
            note += f", {self.other_net} between different plane nets (stitching capacitor, not checked)"
        if self.no_plane:
            note += f", {self.no_plane} with a side over no reference zone"
        return f"{note}; {FILLED if all(self.filled) else OUTLINES}; {NOTE}"


def _changes(board: Board, groups: list[Group], counts: _Counts) -> Iterator[tuple[Group, _Change]]:
    names = sorted(n.name for n in board.nets)
    by_net, delays = net_items(board), StackupDelays(board)  # once per board (phase-18/01)
    for g in groups:
        nets = [n for n in names if any(fnmatch.fnmatchcase(n, p) for p in g.nets)]
        seen = _Vias(board, g.reference, set(nets))
        counts.filled.append(seen.planes.filled)
        for net in nets:
            for vi, _, used, _ in via_stubs(board, net, by_net, delays):
                if len(used) < 2:
                    continue
                via = board.vias[vi]
                at = (via.position.x, via.position.y)
                start, end = seen.refs(used[0], vi), seen.refs(used[-1], vi)
                if not start or not end:
                    counts.no_plane += 1
                    continue
                if set(start) & set(end):
                    continue  # one reference layer serves both sides
                shared = {n for ns in start.values() for n in ns} & {n for ns in end.values() for n in ns}
                if not shared:
                    counts.other_net += 1
                    continue
                counts.checked += 1
                best = math.inf
                for i, v in enumerate(board.vias):
                    if v.net in shared and any(
                        _spans(board, v, a, b) and seen.joined[v.net, a][i] and seen.joined[v.net, b][i]
                        for a in start
                        for b in end
                        if v.net in start[a] & end[b]
                    ):
                        best = min(best, math.dist(at, (v.position.x, v.position.y)))
                yield g, _Change(net, at, used, start, end, shared, best)


def farthest(board: Board, constraints: Constraints) -> str | None:
    """The LISTED nets whose reference changes farthest from a return via, for constraints without max_return_via
    (D-251)."""
    counts = _Counts()
    worst: dict[str, _Change] = {}
    for _, c in _changes(board, [g for g in constraints.spec.groups if g.reference], counts):
        if c.net not in worst or c.best > worst[c.net].best:
            worst[c.net] = c
    if not counts.checked:
        return None
    far = sorted(worst.values(), key=lambda c: (-round(c.best, 3) if math.isfinite(c.best) else -math.inf, c.net))
    rows = [
        f"{c.net} {f'{c.best:.2f} mm' if math.isfinite(c.best) else 'none found'} at {c.at[0]:.1f}/{c.at[1]:.1f} "
        f"({c.used[0]} to {c.used[-1]})"
        for c in far[:LISTED]
    ]
    return f"{counts.note('without a limit, not judged')}; farthest per net: {', '.join(rows)}"


@check("t2.return_via", 2)
def return_via(board: Board, constraints: Constraints) -> CheckResult:
    groups = [g for g in constraints.spec.groups if g.max_return_via is not None]
    if not groups:
        raise SkipCheck("no group has max_return_via", farthest(board, constraints))
    findings: list[Finding] = []
    counts = _Counts()
    rows: dict[str, list[tuple[float, str]]] = {}
    for g, c in _changes(board, groups, counts):
        assert g.max_return_via is not None
        limit, best = g.max_return_via.value, c.best
        rows.setdefault(g.name, []).append((best, c.net))
        if best <= limit + 1e-9:
            continue
        findings.append(
            Finding(
                rule_id="t2.return_via",
                group=g.name,
                method=methods.RETURN_VIA,
                tier=2,
                severity=Severity.WARNING,
                subject=c.net,
                x=round(c.at[0], 3),
                y=round(c.at[1], 3),
                layer=c.used[0],
                measured=round(best, 3) if math.isfinite(best) else None,
                limit=limit,
                unit="mm",
                source=str(g.max_return_via.source),
                message=(
                    f"group {g.name}: via from {c.used[0]} to {c.used[-1]} changes reference from "
                    f"{'/'.join(sorted(c.start))} to {'/'.join(sorted(c.end))}; nearest "
                    f"{'/'.join(sorted(c.shared))} via spanning both "
                    + (f"{best:.2f} mm away" if math.isfinite(best) else "not found")
                ),
            )
        )
    # a change without any via to come back through has no distance: the finding says so
    margins = tuple(
        up_to("t2.return_via", g.name, rows[g.name], g.max_return_via.value, "mm")
        for g in groups
        if g.max_return_via is not None and g.name in rows and all(math.isfinite(d) for d, _ in rows[g.name])
    )
    return CheckResult(findings, note=counts.note(), margins=margins)
