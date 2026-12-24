# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Fault injection on the board model (no file formats here, D-015).

Each seeder returns variants: a modified board, the findings that must appear
(rule id, net) and a description. Candidates are chosen deterministically from
the delay groups of the resolved constraints, skipping nets that already carry
a finding of the expected rule in the baseline run.
"""

from __future__ import annotations

import fnmatch
import math
from collections.abc import Callable
from dataclasses import dataclass
from itertools import pairwise

from skewgate.board.delay import StackupDelays
from skewgate.board.graph import connectivity
from skewgate.board.model import Board, Fill, Point, Segment, Via, Zone
from skewgate.constraints.model import Constraints
from skewgate.constraints.pairs import pair_names


@dataclass(frozen=True)
class Variant:
    fault: str
    description: str
    board: Board
    expected: tuple[tuple[str, str], ...]  # (rule id, net) that must be reported


DETOUR_MM = 5.0
Seeder = Callable[[Board, Constraints, set[tuple[str, str]], int], list[Variant]]


def _group_nets(board: Board, constraints: Constraints, with_field: str) -> list[str]:
    names = sorted(n.name for n in board.nets)
    out: set[str] = set()
    for g in constraints.spec.groups:
        if getattr(g, with_field) is None:
            continue
        refs: set[str] = {g.relative_to, *(n for p in pair_names(g.relative_to) for n in p)} if g.relative_to else set()
        out |= {n for n in names if any(fnmatch.fnmatchcase(n, p) for p in g.nets) and n not in refs}
    return sorted(out)


def _length(s: Segment) -> float:
    return math.hypot(s.end.x - s.start.x, s.end.y - s.start.y)


def _longest(board: Board, net: str, layer: str | None = None) -> int | None:
    best: tuple[float, int] | None = None
    for i, s in enumerate(board.segments):
        ok = s.net == net and (layer is None or s.layer == layer)
        if ok and (best is None or _length(s) > best[0]):
            best = (_length(s), i)
    return best[1] if best else None


def lengthen(board: Board, constraints: Constraints, baseline: set[tuple[str, str]], n: int) -> list[Variant]:
    """Replace the longest segment of a skew-group net by a 5 mm high detour (+10 mm, about 70 ps):
    beyond any +/-25 ps window even for a net that sat at the short edge of it."""
    out: list[Variant] = []
    for net in _group_nets(board, constraints, "max_skew"):
        if ("t1.skew", net) in baseline or len(out) >= n:
            continue
        i = _longest(board, net)
        if i is None:
            continue
        s = board.segments[i]
        ln = _length(s)
        nx, ny = -(s.end.y - s.start.y) / ln * DETOUR_MM, (s.end.x - s.start.x) / ln * DETOUR_MM
        a, b = s.start, s.end
        a2, b2 = Point(x=a.x + nx, y=a.y + ny), Point(x=b.x + nx, y=b.y + ny)
        new = [s.model_copy(update={"start": p, "end": q}) for p, q in ((a, a2), (a2, b2), (b2, b))]
        segs = (*board.segments[:i], *new, *board.segments[i + 1 :])
        desc = f"{net}: segment on {s.layer} replaced by a {DETOUR_MM:g} mm detour (+{2 * DETOUR_MM:g} mm)"
        out.append(Variant("lengthen", desc, board.model_copy(update={"segments": segs}), (("t1.skew", net),)))
    return out


def cut(board: Board, constraints: Constraints, baseline: set[tuple[str, str]], n: int) -> list[Variant]:
    """Remove one segment of a group net so that its pads split into two islands."""
    out: list[Variant] = []
    for net in _group_nets(board, constraints, "max_skew"):
        if ("t1.open_net", net) in baseline or len(out) >= n:
            continue
        idx = sorted(
            (i for i, s in enumerate(board.segments) if s.net == net), key=lambda i: -_length(board.segments[i])
        )
        for i in idx:
            segs = (*board.segments[:i], *board.segments[i + 1 :])
            variant = board.model_copy(update={"segments": segs})
            g = next(g for g in connectivity(variant) if g.net == net)
            if len(g.pad_islands(variant)) > 1:
                desc = f"{net}: segment on {board.segments[i].layer} removed"
                out.append(Variant("cut", desc, variant, (("t1.open_net", net),)))
                break
    return out


def _clip(poly: tuple[Point, ...], axis: str, at: float, keep_low: bool) -> tuple[Point, ...]:
    """Sutherland-Hodgman clip of a polygon against the line axis = at (axis "x" or "y")."""

    def coord(p: Point) -> float:
        return p.x if axis == "x" else p.y

    def inside(p: Point) -> bool:
        return coord(p) <= at if keep_low else coord(p) >= at

    out: list[Point] = []
    for k, cur in enumerate(poly):
        prev = poly[k - 1]
        if inside(cur) != inside(prev):
            t = (at - coord(prev)) / (coord(cur) - coord(prev))
            x, y = prev.x + t * (cur.x - prev.x), prev.y + t * (cur.y - prev.y)
            out.append(Point(x=at, y=y) if axis == "x" else Point(x=x, y=at))
        if inside(cur):
            out.append(cur)
    return tuple(out)


def _side(z: Zone, axis: str, at: float, keep_low: bool) -> Zone:
    """The part of the zone, outline and fills, on one side of the line."""

    def fill(f: Fill) -> Fill:
        corners = tuple(Point(x=x, y=y) for x, y in zip(f.xy[::2], f.xy[1::2], strict=True))
        kept = _clip(corners, axis, at, keep_low)
        return f.model_copy(update={"xy": tuple(v for p in kept for v in (p.x, p.y))})

    fills = None if z.fills is None else tuple(fill(f) for f in z.fills)
    return z.model_copy(update={"outline": _clip(z.outline, axis, at, keep_low), "fills": fills})


def plane_gap(board: Board, constraints: Constraints, baseline: set[tuple[str, str]], n: int) -> list[Variant]:
    """Cut a 1 mm slot across the reference zones under the longest inner-layer segment of a net."""
    out: list[Variant] = []
    copper = list(board.copper_layers)
    for g in constraints.spec.groups:
        if not g.reference:
            continue
        for net in sorted(x.name for x in board.nets if any(fnmatch.fnmatchcase(x.name, p) for p in g.nets)):
            if ("t2.reference_plane", net) in baseline or len(out) >= n:
                continue
            i = _longest(board, net)
            if i is None:
                continue
            s = board.segments[i]
            k = copper.index(s.layer)
            near = {copper[j] for j in (k - 1, k + 1) if 0 <= j < len(copper)}
            # slot across the segment: cut along the axis it crosses most
            axis = "x" if abs(s.end.x - s.start.x) >= abs(s.end.y - s.start.y) else "y"
            at = (s.start.x + s.end.x) / 2 if axis == "x" else (s.start.y + s.end.y) / 2
            if _length(s) < 2.0:
                continue

            def span(z: Zone, axis: str = axis) -> tuple[float, float]:
                vals = [p.x if axis == "x" else p.y for p in z.outline]
                return min(vals), max(vals)

            zones: list[Zone] = []
            for z in board.zones:
                lo, hi = span(z)
                if z.net in g.reference and set(z.layers) & near and lo < at < hi:
                    zones += [_side(z, axis, at - 0.5, True), _side(z, axis, at + 0.5, False)]
                else:
                    zones.append(z)
            zones = [z for z in zones if len(z.outline) >= 3]
            desc = f"{net}: 1 mm slot at {axis}={at:.2f} in {', '.join(g.reference)} zones on {', '.join(sorted(near))}"
            variant = board.model_copy(update={"zones": tuple(zones)})
            out.append(Variant("plane_gap", desc, variant, (("t2.reference_plane", net),)))
    return out


def squeeze(board: Board, constraints: Constraints, baseline: set[tuple[str, str]], n: int) -> list[Variant]:
    """Add a copper run of another group net 0.05 mm (edge) beside a net's longest segment."""
    out: list[Variant] = []
    nets = _group_nets(board, constraints, "max_skew")
    for a, b in pairwise(nets):
        if len(out) >= n:
            break
        i = _longest(board, a)
        if i is None:
            continue
        s = board.segments[i]
        ln = _length(s)
        off = s.width + 0.05
        nx, ny = -(s.end.y - s.start.y) / ln * off, (s.end.x - s.start.x) / ln * off
        extra = Segment(
            start=Point(x=s.start.x + nx, y=s.start.y + ny),
            end=Point(x=s.end.x + nx, y=s.end.y + ny),
            width=s.width,
            layer=s.layer,
            net=b,
        )
        desc = f"{a} / {b}: {ln:.1f} mm of {b} added 0.05 mm (edge) beside {a} on {s.layer}"
        pair = " / ".join(sorted((a, b)))
        out.append(
            Variant(
                "squeeze",
                desc,
                board.model_copy(update={"segments": (*board.segments, extra)}),
                (("t1.parallel_spacing", pair),),
            )
        )
    return out


def via_stub(board: Board, constraints: Constraints, baseline: set[tuple[str, str]], n: int) -> list[Variant]:
    """Turn a blind via of a stub-limited net into a through via whose stub exceeds the limit."""
    out: list[Variant] = []
    copper = board.copper_layers
    delays = StackupDelays(board)
    limits = {
        net: g.max_stub.value
        for g in constraints.spec.groups
        if g.max_stub is not None
        for net in _group_nets(board, constraints, "max_stub")
        if any(fnmatch.fnmatchcase(net, p) for p in g.nets)
    }
    for net in sorted(limits):
        if ("t2.via_stub", net) in baseline or len(out) >= n:
            continue
        for i, v in enumerate(board.vias):
            if v.net != net or v.layers == (copper[0], copper[-1]):
                continue
            stub = delays.via_length(v.layers[1], copper[-1]) or 0.0
            if stub <= limits[net]:
                continue
            through = v.model_copy(update={"layers": (copper[0], copper[-1]), "via_type": "through"})
            vias: tuple[Via, ...] = (*board.vias[:i], through, *board.vias[i + 1 :])
            desc = (
                f"{net}: via {v.layers[0]}-{v.layers[1]} at ({v.position.x:.2f}, {v.position.y:.2f}) "
                f"made through (stub about {stub:.2f} mm)"
            )
            out.append(Variant("via_stub", desc, board.model_copy(update={"vias": vias}), (("t2.via_stub", net),)))
            break
    return out


SEEDERS: dict[str, Seeder] = {
    "lengthen": lengthen,
    "cut": cut,
    "plane_gap": plane_gap,
    "squeeze": squeeze,
    "via_stub": via_stub,
}
NOT_SEEDED = {"xdc_swap": "needs an XDC file in the constraints (fpga.xdc); none for this board"}
