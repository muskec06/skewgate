# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Check t2.track_stub: tracks of group nets that lead nowhere, by length from the last junction to the free end.

An end is free when no other copper of the net holds its centre. From a free end the branch is followed back, over
joints of two tracks and over vias that nothing else uses, to the first pad, area, junction or via that leads on. Loops
have no free end and stay out. The barrel of a via at a free end is t2.via_stub's matter."""

from __future__ import annotations

import fnmatch
import math
from collections.abc import Iterable
from dataclasses import dataclass
from itertools import pairwise

import numpy as np

from skewgate.board.graph import (
    EPS,
    Floats,
    Item,
    build_graph,
    in_pad,
    net_items,
    on_area,
    pad_gap,
    path_dist,
    touching_pairs,
)
from skewgate.board.model import Board
from skewgate.checks.registry import CheckResult, SkipCheck, check
from skewgate.constraints.model import Constraints
from skewgate.report import methods
from skewgate.report.model import Finding, Severity

STEP_MM = 0.01  # of the walk along a track
BESIDE_MM = 0.01  # more than any tolerance in _holds
SOURCE = "netlist: a track joins two places of its net; the limit is the width of the track (rules: docs/rules.md)"


@dataclass(frozen=True)
class Stub:
    net: str
    length: float  # mm, from the last junction to the free end
    width: float  # mm, of the track with the free end
    at: tuple[float, float]  # the free end
    layer: str  # of the free end
    via: bool  # ends in a via that nothing else uses


def _holds(item: Item, p: tuple[float, float], grow: float = 0.0) -> bool:
    """Whether the point is on the item's copper, `grow` mm around it included."""
    if item.kind == "track":
        return path_dist(p, item.path) <= item.width / 2 + grow
    if item.kind == "via":
        assert item.center is not None
        return math.dist(p, item.center) <= item.width / 2 + grow
    if item.kind == "pad":
        return in_pad(p, item, grow) if item.angle is None else pad_gap(p, item) <= grow + EPS
    return bool(on_area(item, np.asarray([p], dtype=np.float64), grow)[0])


def _held(item: Item, points: Floats, grow: float = 0.0) -> list[int]:
    """Positions of the points that the item holds (`_holds`)."""
    if item.kind == "zone":
        return np.flatnonzero(on_area(item, points, grow)).tolist()
    x0, y0, x1, y1 = item.bbox
    x, y, far = points[:, 0], points[:, 1], grow + BESIDE_MM
    far += (x1 - x0 + y1 - y0) / 2 if item.kind == "pad" else 0.0  # the box of a turned pad leaves out its corners
    near = np.flatnonzero((x >= x0 - far) & (x <= x1 + far) & (y >= y0 - far) & (y <= y1 + far)).tolist()
    return [k for k in near if _holds(item, (float(x[k]), float(y[k])), grow)]


def _there(track: Item, others: Iterable[Item]) -> list[Item]:
    """The items with the copper they have on the layer of the track; as they are beside a via."""
    layer = next(iter(track.layers))
    return [o.on(layer) for o in others] if track.kind == "track" else list(others)


def _walk(path: tuple[tuple[float, float], ...]) -> list[tuple[float, tuple[float, float]]]:
    """(distance from the start, point) along a track."""
    out = [(0.0, path[0])]
    for a, b in pairwise(path):
        n, d, before = max(1, math.ceil(math.dist(a, b) / STEP_MM)), math.dist(a, b), out[-1][0]
        out += [
            (before + d * k / n, (a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n)) for k in range(1, n + 1)
        ]
    return out


def _meets(track: Item, start: int, others: Iterable[Item]) -> float | None:
    """Distance from the end `start` (0 or 1) of the track to the first other item on its way: to the middle of a track
    or via, to the edge of a pad or area."""
    steps = _walk(track.path if start == 0 else track.path[::-1])
    points = np.asarray([p for _, p in steps], dtype=np.float64)
    first: float | None = None
    for item in others:
        held = _held(item, points) or _held(item, points, track.width / 2)
        if not held:
            continue
        on = [steps[k] for k in held]
        at = on[0][0]
        if item.kind == "track":
            at = min(on, key=lambda s: (round(path_dist(s[1], item.path), 4), s[0]))[0]
        elif item.kind == "via" and item.center is not None:
            c = item.center
            at = min(on, key=lambda s: math.dist(s[1], c))[0]
        first = at if first is None else min(first, at)
    return first


def track_stubs(board: Board, net: str, items: list[Item]) -> list[Stub]:
    """The dead branches of a net, longest first; copper without a pad is left out (t1.open_net counts pads). A via that
    reaches a plane whose net the file does not give may lead on there (D-260)."""
    planes = set(board.unknown_planes)
    near: dict[int, set[int]] = {i: set() for i in range(len(items))}
    for i, j in touching_pairs(items):
        near[i].add(j)
        near[j].add(i)
    alive = {i for isl in build_graph(net, items).islands if any(items[i].kind == "pad" for i in isl) for i in isl}
    tail: dict[int, Stub] = {}  # what already hangs on an item
    out: list[Stub] = []
    work = sorted(i for i in alive if items[i].kind in ("track", "via"))
    seen: set[tuple[int, int]] = set()  # ends whose stub is known
    while work:
        i = work.pop(0)
        item = items[i]
        if i not in alive:
            continue
        others = _there(item, (items[j] for j in sorted(near[i] & alive)))
        if item.kind == "via":
            if len(others) > 1 or planes & item.layers:
                continue
            assert item.center is not None
            top = min(item.layers, key=board.copper_layers.index)
            stub = tail.get(i) or Stub(net, 0.0, 0.0, item.center, top, True)
        else:
            free = [k for k in (0, 1) if not any(_holds(o, item.ends[k]) for o in others)]
            free = [k for k in free if (i, k) not in seen]
            if not free:
                continue
            k = free[0]
            seen.add((i, k))
            hung = tail.get(i)
            far = _meets(item, k, others)
            if far is None:
                continue
            layer = next(iter(item.layers))
            stub = hung or Stub(net, 0.0, item.width, item.ends[k], layer, False)
            stub = Stub(net, stub.length + far, item.width, stub.at, stub.layer, stub.via)
            if len(free) == 2 or far < _walk(item.path)[-1][0] - max(item.width / 2, STEP_MM):
                out.append(stub)  # it leaves the middle of this track, which leads on
                tail.pop(i, None)
                work.insert(0, i)
                continue
        alive.discard(i)
        on = sorted(near[i] & alive)
        leads = [
            j
            for j in on
            if items[j].kind in ("track", "via")
            and not (items[j].kind == "via" and planes & items[j].layers)
            and _dead_now(items, near, alive, j, seen)
        ]
        if len(on) == 1 and leads:
            j = leads[0]
            if j not in tail or tail[j].length < stub.length:
                tail[j] = stub
            work.insert(0, j)
        elif stub.length > 0:
            out.append(stub)
    return sorted(out, key=lambda s: (-s.length, s.at))


def _dead_now(
    items: list[Item], near: dict[int, set[int]], alive: set[int], j: int, seen: set[tuple[int, int]]
) -> bool:
    others = _there(items[j], (items[n] for n in near[j] & alive))
    if items[j].kind == "via":
        return len(others) < 2
    return any((j, k) not in seen and not any(_holds(o, items[j].ends[k]) for o in others) for k in (0, 1))


def _wrong_pad(board: Board, by_net: dict[str, list[Item]], stub: Stub) -> str | None:
    """The pad of another net that the free end lies on, as U1.A5 (NET): the track went to the wrong pin."""
    for net, items in sorted(by_net.items()):
        for item in items if net != stub.net else ():
            if item.kind == "pad" and stub.layer in item.layers and _holds(item.on(stub.layer), stub.at):
                pad = board.pads[item.index]
                return f"{pad.refdes}.{pad.pin} ({net})"
    return None


def group_of(constraints: Constraints, net: str) -> str | None:
    """The first group whose patterns match the net."""
    groups = constraints.spec.groups
    return next((g.name for g in groups if any(fnmatch.fnmatchcase(net, p) for p in g.nets)), None)


@check("t2.track_stub", 2)
def track_stub(board: Board, constraints: Constraints) -> CheckResult:
    if not constraints.spec.groups:
        raise SkipCheck("no groups in constraints")
    by_net = net_items(board)
    findings: list[Finding] = []
    nets = 0
    for net in sorted(n.name for n in board.nets):
        group = group_of(constraints, net)
        if group is None or net not in by_net:
            continue
        nets += 1
        for stub in track_stubs(board, net, by_net[net]):
            if stub.length <= stub.width:
                continue  # no longer than the track is wide: its round end, not a branch
            way = "ends in a via that nothing else uses" if stub.via else "ends free"
            if not stub.via and (pad := _wrong_pad(board, by_net, stub)):
                way = f"ends on {pad}, a pad of another net"
            findings.append(
                Finding(
                    rule_id="t2.track_stub",
                    group=group,
                    method=methods.TRACK_STUB,
                    tier=2,
                    severity=Severity.WARNING,
                    subject=net,
                    x=stub.at[0],
                    y=stub.at[1],
                    layer=stub.layer,
                    measured=round(stub.length, 3),
                    limit=stub.width,
                    unit="mm",
                    source=SOURCE,
                    message=f"{stub.length:.2f} mm of track after the last junction {way}",
                )
            )
    return CheckResult(findings=findings, note=f"track stubs: {len(findings)} on {nets} group nets")
