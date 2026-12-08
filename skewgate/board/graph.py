# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Mustafa Keceli
"""Per-net connectivity from pads, tracks, arcs, vias and zone outlines.

Rules (approximations, stated so reports can say what was assumed):
- A track connects to another item on a shared copper layer when one of its
  ends lies on the other item (inside a pad, a via ring or a track's width).
- A via spans every copper layer between its two layers.
- A pad's copper shape is its size rectangle in either orientation (pad
  rotation is not in the model); a through-hole pad joins all its layers.
- A zone is treated as filled across its outline (fills are not read), so it
  joins same-net pads, vias and track ends inside the outline on its layers.
"""

from __future__ import annotations

import math
from collections import defaultdict
from collections.abc import Iterator
from dataclasses import dataclass, field
from itertools import pairwise

from skewgate.board.model import Board, Pad, Point

EPS = 1e-4  # mm
type XY = tuple[float, float]


@dataclass(frozen=True)
class Item:
    kind: str  # pad | track | via | zone
    index: int  # position in the board's list for that kind
    layers: frozenset[str]
    bbox: tuple[float, float, float, float]
    ends: tuple[XY, ...] = ()  # track ends
    path: tuple[XY, ...] = ()  # track centerline (arc: start, mid, end)
    width: float = 0.0  # track width or via diameter
    center: XY | None = None  # pad / via center
    half: XY = (0.0, 0.0)  # pad half size
    outline: tuple[XY, ...] = ()  # zone


@dataclass
class NetGraph:
    net: str
    items: list[Item]
    islands: list[list[int]] = field(default_factory=list[list[int]])  # item indices per island, pads first

    def pad_islands(self, board: Board) -> list[list[Pad]]:
        """Islands that hold at least one pad, as pad lists, largest first."""
        pads = board.pads
        out = [[pads[self.items[i].index] for i in isl if self.items[i].kind == "pad"] for isl in self.islands]
        out = [isl for isl in out if isl]
        return sorted(out, key=lambda isl: (-len(isl), isl[0].refdes, isl[0].pin))


def _seg_dist(p: XY, a: XY, b: XY) -> float:
    ax, ay = a
    dx, dy = b[0] - ax, b[1] - ay
    length2 = dx * dx + dy * dy
    t = 0.0 if length2 == 0 else max(0.0, min(1.0, ((p[0] - ax) * dx + (p[1] - ay) * dy) / length2))
    return math.hypot(p[0] - ax - t * dx, p[1] - ay - t * dy)


def path_dist(p: XY, path: tuple[XY, ...]) -> float:
    return min(_seg_dist(p, a, b) for a, b in pairwise(path))


def in_pad(p: XY, pad: Item, grow: float = 0.0) -> bool:
    assert pad.center is not None
    dx, dy = abs(p[0] - pad.center[0]), abs(p[1] - pad.center[1])
    hx, hy = pad.half[0] + grow + EPS, pad.half[1] + grow + EPS
    return (dx <= hx and dy <= hy) or (dx <= hy and dy <= hx)


def _cross(a: XY, b: XY, c: XY, d: XY) -> bool:
    """Proper intersection of segments ab and cd."""

    def orient(p: XY, q: XY, r: XY) -> float:
        return (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0])

    d1, d2 = orient(c, d, a), orient(c, d, b)
    d3, d4 = orient(a, b, c), orient(a, b, d)
    return d1 * d2 < 0 and d3 * d4 < 0


def path_gap(a: tuple[XY, ...], b: tuple[XY, ...]) -> float:
    """Smallest distance between two centerlines (straight parts of each path)."""
    if len(a) == 2 and len(b) == 2 and _cross(a[0], a[1], b[0], b[1]):
        return 0.0
    return min(min(path_dist(p, b) for p in a), min(path_dist(p, a) for p in b))


def track_in_pad(path: tuple[XY, ...], width: float, pad: Item) -> bool:
    """Track copper overlaps the pad rectangle (either orientation, as `in_pad`)."""
    assert pad.center is not None
    cx, cy = pad.center
    for hx, hy in {pad.half, (pad.half[1], pad.half[0])}:
        if any(_rect_dist(p, cx, cy, hx, hy) <= width / 2 + EPS for p in path):
            return True
        corners = ((cx - hx, cy - hy), (cx + hx, cy - hy), (cx + hx, cy + hy), (cx - hx, cy + hy))
        if any(path_dist(c, path) <= width / 2 + EPS for c in corners):
            return True
        edges = list(pairwise((*corners, corners[0])))
        if any(_cross(a, b, c, d) for a, b in pairwise(path) for c, d in edges):
            return True
    return False


def _rect_dist(p: XY, cx: float, cy: float, hx: float, hy: float) -> float:
    dx = max(abs(p[0] - cx) - hx, 0.0)
    dy = max(abs(p[1] - cy) - hy, 0.0)
    return math.hypot(dx, dy)


def in_polygon(p: XY, poly: tuple[XY, ...]) -> bool:
    x, y = p
    inside = False
    n = len(poly)
    for i in range(n):
        (x1, y1), (x2, y2) = poly[i], poly[(i + 1) % n]
        if (y1 > y) != (y2 > y) and x < x1 + (y - y1) * (x2 - x1) / (y2 - y1):
            inside = not inside
    return inside


def zones_overlap(a: tuple[XY, ...], b: tuple[XY, ...]) -> bool:
    """Outlines share area: a vertex inside the other, or crossing edges."""
    if any(in_polygon(p, b) for p in a) or any(in_polygon(p, a) for p in b):
        return True
    ea = list(pairwise((*a, a[0])))
    eb = list(pairwise((*b, b[0])))
    return any(_cross(p, q, r, t) for p, q in ea for r, t in eb)


def _points(item: Item) -> tuple[XY, ...]:
    """Points that must lie in a zone or pad for this item to join it."""
    if item.kind == "track":
        return item.ends
    return (item.center,) if item.center is not None else ()


def _reach(item: Item) -> float:
    """Copper radius around the item's points: half the track width or via diameter, the
    smaller half side of a pad."""
    if item.kind == "pad":
        return min(item.half)
    return item.width / 2


def _in_zone(outline: tuple[XY, ...], pts: tuple[XY, ...], reach: float) -> bool:
    """A point inside the outline, or copper within `reach` of its edge (a via centred on the
    boundary overlaps the fill)."""
    if any(in_polygon(p, outline) for p in pts):
        return True
    ring = (*outline, outline[0])
    return reach > 0 and any(path_dist(p, ring) <= reach + EPS for p in pts)


def touches(a: Item, b: Item) -> bool:
    if not (a.layers & b.layers):
        return False
    if a.kind == "zone" or b.kind == "zone":
        zone, other = (a, b) if a.kind == "zone" else (b, a)
        if other.kind == "zone":  # same-net zones that overlap fill as one area
            return zones_overlap(zone.outline, other.outline)
        return _in_zone(zone.outline, _points(other), _reach(other))
    if b.kind == "track" and a.kind != "track":
        a, b = b, a
    if a.kind == "track":
        if b.kind == "track":
            return path_gap(a.path, b.path) <= (a.width + b.width) / 2 + EPS
        if b.kind == "via":
            assert b.center is not None
            return path_dist(b.center, a.path) <= a.width / 2 + b.width / 2 + EPS
        return track_in_pad(a.path, a.width, b)  # pad
    if a.kind == "via" and b.kind == "via":
        assert a.center is not None and b.center is not None
        return math.dist(a.center, b.center) <= (a.width + b.width) / 2 + EPS
    if a.kind == "pad" and b.kind == "pad":
        assert a.center is not None
        return in_pad(a.center, b, grow=max(a.half))
    via, pad = (a, b) if a.kind == "via" else (b, a)
    assert via.center is not None
    assert pad.center is not None
    if in_pad(via.center, pad):
        return True
    # via ring overlapping the pad: tested against the pad's inscribed circle so that a
    # dog-bone via next to a BGA ball does not short-cut its neck (D-058)
    return math.dist(via.center, pad.center) <= min(pad.half) + via.width / 2 + EPS


def _bbox(points: list[XY], grow: float) -> tuple[float, float, float, float]:
    xs = [p[0] for p in points]
    ys = [p[1] for p in points]
    return (min(xs) - grow, min(ys) - grow, max(xs) + grow, max(ys) + grow)


def _xy(p: Point) -> XY:
    return (p.x, p.y)


def net_items(board: Board) -> dict[str, list[Item]]:
    """All connectable items grouped by net name (items without a net are dropped)."""
    copper = board.copper_layers
    order = {name: i for i, name in enumerate(copper)}
    out: dict[str, list[Item]] = defaultdict(list)
    for i, pad in enumerate(board.pads):
        if pad.net:
            c = _xy(pad.position)
            half = (pad.size[0] / 2, pad.size[1] / 2)
            layers = frozenset(la for la in pad.layers if la in order)
            out[pad.net].append(Item("pad", i, layers, _bbox([c], max(half) + EPS), center=c, half=half))
    for i, seg in enumerate(board.segments):
        if seg.net:
            ends = (_xy(seg.start), _xy(seg.end))
            out[seg.net].append(
                Item("track", i, frozenset({seg.layer}), _bbox(list(ends), seg.width), ends, ends, seg.width)
            )
    for i, arc in enumerate(board.arcs):
        if arc.net:
            path = (_xy(arc.start), _xy(arc.mid), _xy(arc.end))
            ends = (path[0], path[2])
            index = len(board.segments) + i  # arcs are numbered after the segments
            bbox = _bbox(list(path), arc.width)
            out[arc.net].append(Item("track", index, frozenset({arc.layer}), bbox, ends, path, arc.width))
    for i, via in enumerate(board.vias):
        if via.net:
            lo, hi = sorted(order.get(name, 0) for name in via.layers)
            c = _xy(via.position)
            layers = frozenset(copper[lo : hi + 1])
            out[via.net].append(Item("via", i, layers, _bbox([c], via.size), center=c, width=via.size))
    for i, zone in enumerate(board.zones):
        if zone.net and len(zone.outline) >= 3:
            outline = tuple(_xy(p) for p in zone.outline)
            out[zone.net].append(Item("zone", i, frozenset(zone.layers), _bbox(list(outline), EPS), outline=outline))
    return out


def touching_pairs(items: list[Item]) -> Iterator[tuple[int, int]]:
    """Index pairs of touching items; candidates come from a sweep on bbox x."""
    order = sorted(range(len(items)), key=lambda i: items[i].bbox[0])
    for pos, i in enumerate(order):
        a = items[i]
        for j in order[pos + 1 :]:
            b = items[j]
            if b.bbox[0] > a.bbox[2]:
                break
            if b.bbox[1] > a.bbox[3] or b.bbox[3] < a.bbox[1]:
                continue
            if touches(a, b):
                yield i, j


def build_graph(net: str, items: list[Item]) -> NetGraph:
    """Union-find over touching items."""
    parent = list(range(len(items)))

    def find(i: int) -> int:
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    for i, j in touching_pairs(items):
        ri, rj = find(i), find(j)
        if ri != rj:
            parent[ri] = rj
    groups: dict[int, list[int]] = defaultdict(list)
    for i in range(len(items)):
        groups[find(i)].append(i)
    return NetGraph(net=net, items=items, islands=list(groups.values()))


def connectivity(board: Board) -> list[NetGraph]:
    """One graph per net that has items, in net-name order."""
    return [build_graph(net, items) for net, items in sorted(net_items(board).items())]
