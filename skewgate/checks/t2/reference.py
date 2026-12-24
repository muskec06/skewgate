# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Checks t2.layer_role (tracks on plane layers) and t2.reference_plane (gaps under group nets).

The planes are the fills stored in the board file, else the zone outlines (skewgate/board/planes.py). The void that a
plane leaves around a net's own vias is part of every layer change and not counted; what is left is measured per gap
(D-204). A gap longer than such a void is an error; a shorter one, mostly the edge of another via's clearance hole, a
warning.
"""

from __future__ import annotations

import fnmatch
import math
from collections import defaultdict
from dataclasses import dataclass, replace

import numpy as np

from skewgate.board.graph import EPS, Bools, Floats
from skewgate.board.length import arc_length
from skewgate.board.model import Arc, Board, Segment
from skewgate.board.planes import FILLED, OUTLINES, Hole, Planes, voids
from skewgate.checks.registry import CheckResult, SkipCheck, check
from skewgate.constraints.model import Constraints
from skewgate.report import methods
from skewgate.report.model import Finding, Severity

STEP_MM = 0.1  # between tested points; a shorter gap cannot be told from the edge of a clearance hole
type XY = tuple[float, float]


@check("t2.layer_role", 2)
def layer_role(board: Board, constraints: Constraints) -> list[Finding]:
    planes = [r for r in constraints.spec.layers if r.role == "plane"]
    if not planes:
        raise SkipCheck("no plane layers in constraints")
    findings: list[Finding] = []
    for role in planes:
        per_net: dict[str, list[Segment]] = defaultdict(list)
        for seg in board.segments:
            if seg.layer == role.name and seg.net and seg.net not in role.nets:
                per_net[seg.net].append(seg)
        allowed = role.max_escape.value if role.max_escape else 0.0
        source = (
            str(role.max_escape.source) if role.max_escape else (str(role.source) if role.source else "layer roles")
        )
        for net in sorted(per_net):
            segs = per_net[net]
            total = sum(math.dist((s.start.x, s.start.y), (s.end.x, s.end.y)) for s in segs)
            if total <= allowed + 1e-9:
                continue
            first = segs[0]
            findings.append(
                Finding(
                    rule_id="t2.layer_role",
                    method=methods.LAYER_ROLE,
                    tier=2,
                    severity=Severity.ERROR,
                    subject=net,
                    x=first.start.x,
                    y=first.start.y,
                    layer=role.name,
                    measured=round(total, 3),
                    limit=round(allowed, 3),
                    unit="mm",
                    source=source,
                    message=f"{total:.2f} mm of {net} on plane layer {role.name} ({', '.join(role.nets) or 'no net'})",
                )
            )
    return findings


def _neighbours(board: Board, layer: str) -> list[str]:
    copper = list(board.copper_layers)
    if layer not in copper:
        return []
    i = copper.index(layer)
    return [copper[j] for j in (i - 1, i + 1) if 0 <= j < len(copper)]


def _arc_points(arc: Arc, n: int) -> list[XY]:
    """n + 1 points evenly along the arc through start, mid and end."""
    (x1, y1), (x2, y2), (x3, y3) = ((p.x - arc.start.x, p.y - arc.start.y) for p in (arc.start, arc.mid, arc.end))
    d = 2 * (x1 * (y2 - y3) + x2 * (y3 - y1) + x3 * (y1 - y2))
    if abs(d) < 1e-12:  # straight
        return [(arc.start.x + x3 * k / n, arc.start.y + y3 * k / n) for k in range(n + 1)]
    ux = ((x2**2 + y2**2) * (y3 - y1) + (x3**2 + y3**2) * (y1 - y2)) / d
    uy = ((x2**2 + y2**2) * (x1 - x3) + (x3**2 + y3**2) * (x2 - x1)) / d
    turn = arc_length((x1, y1), (x2, y2), (x3, y3)) / math.hypot(ux, uy)
    a1 = math.atan2(y1 - uy, x1 - ux)
    if (math.atan2(y2 - uy, x2 - ux) - a1) % (2 * math.pi) > turn:
        turn = -turn
    r, cx, cy = math.hypot(ux, uy), arc.start.x + ux, arc.start.y + uy
    return [(cx + r * math.cos(a1 + turn * k / n), cy + r * math.sin(a1 + turn * k / n)) for k in range(n + 1)]


@dataclass(frozen=True)
class _Track:
    """A track or arc as points at most STEP_MM apart, both ends included."""

    layer: str
    points: Floats
    step: float


def _tracks(board: Board) -> dict[str, list[_Track]]:
    out: dict[str, list[_Track]] = defaultdict(list)
    for s in board.segments:
        a, b = (s.start.x, s.start.y), (s.end.x, s.end.y)
        length = math.dist(a, b)
        if s.net and length > 0:
            n = max(1, math.ceil(length / STEP_MM))
            pts = [(a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n) for k in range(n + 1)]
            out[s.net].append(_Track(s.layer, np.asarray(pts, dtype=np.float64), length / n))
    for arc in board.arcs:
        length = arc_length(*((p.x, p.y) for p in (arc.start, arc.mid, arc.end)))
        if arc.net and length > 0:
            n = max(1, math.ceil(length / STEP_MM))
            out[arc.net].append(_Track(arc.layer, np.asarray(_arc_points(arc, n), dtype=np.float64), length / n))
    return out


def _holes(board: Board, nets: set[str]) -> list[Hole]:
    copper = board.copper_layers
    order = {name: i for i, name in enumerate(copper)}
    out: list[Hole] = []
    for v in board.vias:
        if v.net in nets:
            lo, hi = sorted(order.get(name, 0) for name in v.layers)
            out.append(Hole(v.net or "", (v.position.x, v.position.y), v.size / 2, frozenset(copper[lo : hi + 1])))
    for p in board.pads:
        on = frozenset(la for la in p.layers if la in order)
        if p.net in nets and len(on) > 1:
            out.append(Hole(p.net or "", (p.position.x, p.position.y), min(p.size) / 2, on))
    return out


def _off_plane(board: Board, planes: Planes, nets: tuple[str, ...], tracks: list[_Track]) -> dict[int, Bools]:
    """id of a track -> which of its points have no copper of `nets` above or below; one query per layer."""
    out: dict[int, Bools] = {}
    for layer in sorted({t.layer for t in tracks}):
        here = [t for t in tracks if t.layer == layer]
        bad = ~planes.over(np.concatenate([t.points for t in here]), nets, _neighbours(board, layer))
        at = 0
        for t in here:
            out[id(t)] = bad[at : at + len(t.points)]
            at += len(t.points)
    return out


@dataclass(frozen=True)
class Gap:
    """Track in one piece without the reference plane above or below."""

    length: float
    at: XY
    layer: str


def _gaps(tracks: list[_Track], off: list[Bools]) -> list[Gap]:
    """Runs of points off the plane, joined where the tracks of one layer meet; longest first."""
    runs: list[Gap] = []
    parent: list[int] = []
    ends: dict[tuple[str, float, float], int] = {}

    def root(i: int) -> int:
        while parent[i] != i:
            i = parent[i]
        return i

    for t, bad in zip(tracks, off, strict=True):
        last = len(bad) - 1
        edges = np.flatnonzero(np.diff(np.concatenate(([False], bad, [False])).astype(np.int8)))
        for a, b in zip(edges[::2].tolist(), (edges[1::2] - 1).tolist(), strict=True):
            # a point off the plane stands for half a step to each side
            length = (b - a + 1 - 0.5 * ((a == 0) + (b == last))) * t.step
            x, y = t.points[(a + b) // 2].tolist()
            runs.append(Gap(length, (x, y), t.layer))
            parent.append(len(parent))
            for k in {a, b} & {0, last}:
                ex, ey = t.points[k].tolist()
                key = (t.layer, round(ex, 4), round(ey, 4))
                parent[root(len(parent) - 1)] = root(ends.setdefault(key, len(parent) - 1))
    joined: dict[int, list[Gap]] = defaultdict(list)
    for i, run in enumerate(runs):
        joined[root(i)].append(run)
    parts = joined.values()
    out = [replace(max(p, key=lambda r: (r.length, r.at)), length=sum(r.length for r in p)) for p in parts]
    return sorted(out, key=lambda r: (-r.length, r.layer, r.at))


@check("t2.reference_plane", 2)
def reference_plane(board: Board, constraints: Constraints) -> CheckResult:
    groups = [g for g in constraints.spec.groups if g.reference]
    if not groups:
        raise SkipCheck("no group names a reference")
    findings: list[Finding] = []
    filled: list[bool] = []
    tracks = _tracks(board)
    plane_nets = sorted({z.net for z in board.zones if z.net})
    everything = Planes(board, plane_nets)
    for g in groups:
        nets = sorted({n.name for n in board.nets if any(fnmatch.fnmatchcase(n.name, p) for p in g.nets)})
        planes = Planes(board, g.reference)
        filled.append(planes.filled)
        holes = _holes(board, set(nets))
        void = voids(planes, holes, g.reference, board.copper_layers)
        own: dict[str, list[Hole]] = defaultdict(list)
        for h in holes:
            own[h.net].append(h)
        source = next((str(lim.source) for _, lim in g.limits()), str(g.source) if g.source else "constraints")
        off_plane = _off_plane(board, planes, g.reference, [t for net in nets for t in tracks[net]])
        for net in nets:
            off: list[Bools] = []
            one = 0.0  # diameter of the largest void around one of the net's vias
            for t in tracks[net]:
                near = _neighbours(board, t.layer)
                bad = off_plane[id(t)]
                for h in own[net] if bad.any() else ():
                    radius = max((void.get((h.at, la), 0.0) for la in near), default=0.0)
                    one = max(one, 2 * radius)
                    bad &= np.hypot(t.points[:, 0] - h.at[0], t.points[:, 1] - h.at[1]) > radius + EPS
                off.append(bad)
            gaps = [r for r in _gaps(tracks[net], off) if r.length > STEP_MM + EPS]  # one point is not a length
            if not gaps:
                continue
            worst, total = gaps[0], sum(r.length for r in gaps)
            small = worst.length <= one + STEP_MM
            text = f"{worst.length:.2f} mm of {net} not over {'/'.join(g.reference)} on an adjacent layer"
            if len(gaps) > 1:
                text += f", the longest of {len(gaps)} gaps with {total:.2f} mm in all"
            if small:
                text += f"; no longer than the clearance hole around one via ({one:.2f} mm)"
            there = [
                (la, [n for n in plane_nets if everything.over(np.asarray([worst.at]), [n], [la])[0]])
                for la in _neighbours(board, worst.layer)
            ]
            text += "; there " + ", ".join(f"{la} has {'/'.join(on) or 'no copper'}" for la, on in there)
            findings.append(
                Finding(
                    rule_id="t2.reference_plane",
                    group=g.name,
                    over=tuple(sorted({n for _, on in there for n in on})),
                    method=methods.ZONE_UNDER_TRACK,
                    tier=2,
                    severity=Severity.WARNING if small else Severity.ERROR,
                    subject=net,
                    x=round(worst.at[0], 3),
                    y=round(worst.at[1], 3),
                    layer=worst.layer,
                    measured=round(worst.length, 3),
                    limit=0.0,
                    unit="mm",
                    source=source,
                    message=f"group {g.name}: {text}",
                )
            )
    return CheckResult(findings, note=f"reference planes: {FILLED if all(filled) else OUTLINES}")
